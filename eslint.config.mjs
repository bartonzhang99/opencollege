import next from "eslint-config-next/core-web-vitals";
import typescript from "eslint-config-next/typescript";
import a11y from "eslint-plugin-jsx-a11y";

// Violations that existed when a rule was added are listed in eslint-suppressions.json.
// Lint fails on any new one, and also when a listed one is fixed but not removed (pnpm lint:prune).
const config = [
  {
    ignores: ["**/.next/**", "**/next-env.d.ts", "**/playwright-report/**", "**/test-results/**"],
  },
  ...next,
  ...typescript,
  {
    settings: { next: { rootDir: "apps/web" }, react: { version: "19" } },
    rules: { "@typescript-eslint/no-explicit-any": "error" },
  },
  {
    files: ["apps/{web,mobile}/**/*.tsx"],
    rules: {
      ...a11y.flatConfigs.recommended.rules,
      // Visible text belongs in packages/i18n.
      "react/jsx-no-literals": [
        "error",
        { allowedStrings: ["·", "%", "$", "→", "…", "✓", "—", "/", ",", ".", ":", "(", ")"] },
      ],
      "no-restricted-syntax": [
        "error",
        {
          selector: "JSXAttribute[name.name=/^(aria-label|placeholder|title|alt)$/] > Literal",
          message: "Take this text from packages/i18n.",
        },
      ],
    },
  },
  {
    files: ["apps/{web,mobile}/**/*.{ts,tsx}", "packages/*/src/**/*.{ts,tsx}"],
    ignores: ["**/*.test.ts", "apps/web/e2e/**", "packages/i18n/src/**", "packages/api-client/src/schemas.ts"],
    rules: {
      complexity: ["error", 15],
      "max-lines": ["error", { max: 300, skipBlankLines: true, skipComments: true }],
      "max-lines-per-function": ["error", { max: 150, skipBlankLines: true, skipComments: true }],
    },
  },
];

export default config;
