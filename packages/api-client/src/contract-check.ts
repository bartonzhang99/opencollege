import { z } from "zod";

/** The parts of an OpenAPI (JSON Schema) type that the comparison reads. */
export type ApiSchema = {
  readonly $ref?: string;
  readonly type?: string;
  readonly enum?: readonly unknown[];
  readonly const?: unknown;
  readonly anyOf?: readonly ApiSchema[];
  readonly oneOf?: readonly ApiSchema[];
  readonly items?: ApiSchema;
  readonly properties?: Readonly<Record<string, ApiSchema>>;
  readonly additionalProperties?: boolean | ApiSchema;
  readonly required?: readonly string[];
  readonly minLength?: number;
  readonly maxLength?: number;
  readonly minItems?: number;
  readonly maxItems?: number;
  readonly minimum?: number;
  readonly maximum?: number;
  readonly exclusiveMinimum?: number;
  readonly exclusiveMaximum?: number;
};

type Direction = "request" | "response";

/**
 * Lists the ways a web schema disagrees with the API.
 * Requests: the web must not send what the API rejects.
 * Responses: the web must not reject what the API sends.
 */
export function compareWithApi(
  direction: Direction,
  web: z.ZodTypeAny,
  api: ApiSchema,
  components: Readonly<Record<string, ApiSchema>>,
): readonly string[] {
  const check = new ContractCheck(direction, components);
  check.compare("body", web, api);
  return check.problems;
}

class ContractCheck {
  readonly problems: string[] = [];

  constructor(
    private readonly direction: Direction,
    private readonly components: Readonly<Record<string, ApiSchema>>,
  ) {}

  private resolve(schema: ApiSchema): ApiSchema {
    const name = schema.$ref?.split("/").pop();
    const target = name ? this.components[name] : undefined;
    return target ? this.resolve(target) : schema;
  }

  /** Splits a type into its non-null variants and whether null is allowed. */
  private variantsOf(schema: ApiSchema) {
    const flatten = (item: ApiSchema): readonly ApiSchema[] => {
      const resolved = this.resolve(item);
      return (resolved.anyOf ?? resolved.oneOf)?.flatMap(flatten) ?? [resolved];
    };
    const all = flatten(schema);
    const variants = all.filter((item) => item.type !== "null");
    return { variants, nullable: variants.length < all.length };
  }

  private report(path: string, problem: string): void {
    this.problems.push(`${path}: ${problem}`);
  }

  private compareObject(path: string, object: z.AnyZodObject, target: ApiSchema) {
    const shape: Record<string, z.ZodTypeAny> = object.shape;
    const properties = target.properties ?? {};
    for (const [key, field] of Object.entries(shape)) {
      const property = properties[key];
      if (property) {
        this.compare(`${path}.${key}`, field, property);
      } else if (this.direction === "request" || !field.isOptional()) {
        this.report(`${path}.${key}`, "missing in the API");
      }
      if (this.direction === "request" && field.isOptional() && target.required?.includes(key)) {
        this.report(`${path}.${key}`, "required by the API, optional in the web");
      }
    }
    if (this.direction === "request") {
      for (const key of target.required ?? []) {
        if (!(key in shape)) {
          this.report(`${path}.${key}`, "required by the API, missing in the web");
        }
      }
    }
  }

  private compareUnion(
    path: string,
    options: readonly z.ZodTypeAny[],
    variants: readonly ApiSchema[],
  ) {
    const literalOptions = options.filter((option) => option instanceof z.ZodLiteral);
    if (literalOptions.length === options.length) {
      this.compareValues(path, literalOptions.map((option) => option.value), variants);
      return;
    }
    const tagOf = (option: z.ZodTypeAny) =>
      option instanceof z.ZodObject
        ? Object.entries<z.ZodTypeAny>(option.shape).flatMap(([key, field]) =>
            field instanceof z.ZodLiteral ? [{ key, value: field.value }] : [],
          )[0]
        : undefined;
    const matched = new Set<ApiSchema>();
    for (const option of options) {
      const tag = tagOf(option);
      const variant = variants.find(
        (item) => tag && valuesOf(this.resolve(item.properties?.[tag.key] ?? {}))?.includes(tag.value),
      );
      if (variant) {
        matched.add(variant);
        this.compare(`${path}<${String(tag?.value)}>`, option, variant);
      } else {
        this.report(path, `the API has no variant ${JSON.stringify(tag?.value)}`);
      }
    }
    if (this.direction === "response" && matched.size < variants.length) {
      this.report(path, "the API has a variant that the web does not list");
    }
  }

  private compareValues(
    path: string,
    webValues: readonly unknown[],
    variants: readonly ApiSchema[],
  ) {
    const apiValues = variants.flatMap((variant) => valuesOf(variant) ?? [undefined]);
    if (apiValues.includes(undefined)) {
      if (this.direction === "response") {
        this.report(path, "fixed values in the web, any value in the API");
      }
      return;
    }
    const [sent, accepted] =
      this.direction === "request" ? [webValues, apiValues] : [apiValues, webValues];
    for (const value of sent.filter((item) => !accepted.includes(item))) {
      this.report(path, `${JSON.stringify(value)} is not accepted by the ${this.direction === "request" ? "API" : "web"}`);
    }
  }

  /** The sender's range must fit inside the receiver's range. */
  private compareRange(
    path: string,
    unit: string,
    webRange: { readonly min: number | null; readonly max: number | null },
    apiRange: { readonly min: number | undefined; readonly max: number | undefined },
  ) {
    if (this.direction === "response") {
      return;
    }
    if (apiRange.max !== undefined && (webRange.max ?? Infinity) > apiRange.max) {
      this.report(path, `the API allows at most ${apiRange.max} ${unit}, the web ${webRange.max ?? "any"}`);
    }
    if (apiRange.min !== undefined && (webRange.min ?? -Infinity) < apiRange.min) {
      this.report(path, `the API needs at least ${apiRange.min} ${unit}, the web ${webRange.min ?? "any"}`);
    }
  }

  private expectType(path: string, target: ApiSchema, ...types: readonly string[]) {
    if (!target.type || !types.includes(target.type)) {
      this.report(path, `${types[0]} in the web, ${target.type ?? "untyped"} in the API`);
      return false;
    }
    return true;
  }

  compare(path: string, schema: z.ZodTypeAny, target: ApiSchema): void {
    const { variants, nullable } = this.variantsOf(target);
    if (this.direction === "response" && nullable && !schema.isNullable()) {
      this.report(path, "the API may send null");
    }
    if (this.direction === "request" && !nullable && schema.isNullable()) {
      this.report(path, "the API does not accept null");
    }
    this.compareVariants(path, unwrap(schema), variants);
  }

  private compareVariants(
    path: string,
    schema: z.ZodTypeAny,
    variants: readonly ApiSchema[],
  ): void {
    if (schema instanceof z.ZodDiscriminatedUnion || schema instanceof z.ZodUnion) {
      this.compareUnion(path, [...schema.options], variants);
      return;
    }
    if (schema instanceof z.ZodEnum) {
      this.compareValues(path, schema.options, variants);
      return;
    }
    if (schema instanceof z.ZodLiteral) {
      this.compareValues(path, [schema.value], variants);
      return;
    }
    const [target] = variants;
    if (!target || variants.length > 1) {
      this.report(path, "one type in the web, several in the API");
      return;
    }
    if (schema instanceof z.ZodObject) {
      if (this.expectType(path, target, "object")) {
        this.compareObject(path, schema, target);
      }
    } else if (schema instanceof z.ZodRecord) {
      if (this.expectType(path, target, "object") && typeof target.additionalProperties === "object") {
        this.compare(`${path}{}`, schema.valueSchema, target.additionalProperties);
      }
    } else if (schema instanceof z.ZodArray) {
      this.compareArray(path, schema, target);
    } else {
      this.compareScalar(path, schema, target);
    }
  }

  private compareArray(path: string, schema: z.ZodArray<z.ZodTypeAny>, target: ApiSchema): void {
    if (!this.expectType(path, target, "array")) {
      return;
    }
    const { minLength, maxLength } = schema._def;
    this.compareRange(
      path,
      "items",
      { min: minLength?.value ?? null, max: maxLength?.value ?? null },
      { min: target.minItems, max: target.maxItems },
    );
    this.compare(`${path}[]`, schema.element, target.items ?? {});
  }

  private compareScalar(path: string, schema: z.ZodTypeAny, target: ApiSchema): void {
    if (schema instanceof z.ZodString) {
      if (this.expectType(path, target, "string")) {
        this.compareRange(
          path,
          "characters",
          { min: schema.minLength, max: schema.maxLength },
          { min: target.minLength, max: target.maxLength },
        );
      }
    } else if (schema instanceof z.ZodNumber) {
      const onlyIntegers = schema.isInt && this.direction === "response";
      if (this.expectType(path, target, ...(onlyIntegers ? ["integer"] : ["number", "integer"]))) {
        this.compareRange(
          path,
          "in value",
          { min: schema.minValue, max: schema.maxValue },
          {
            min: target.minimum ?? target.exclusiveMinimum,
            max: target.maximum ?? target.exclusiveMaximum,
          },
        );
      }
    } else if (schema instanceof z.ZodBoolean) {
      this.expectType(path, target, "boolean");
    } else {
      this.report(path, `the contract check does not support ${schema.constructor.name}`);
    }
  }
}

function valuesOf(schema: ApiSchema): readonly unknown[] | undefined {
  return schema.enum ?? (schema.const === undefined ? undefined : [schema.const]);
}

function unwrap(schema: z.ZodTypeAny): z.ZodTypeAny {
  return schema instanceof z.ZodOptional || schema instanceof z.ZodNullable
    ? unwrap(schema.unwrap())
    : schema;
}
