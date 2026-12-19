import { createClient } from "@opencollege/api-client";
import { messagesFor } from "@opencollege/i18n";
import type { Locale } from "@opencollege/shared";
import { StatusBar } from "expo-status-bar";
import { useMemo, useState } from "react";
import { Pressable, SafeAreaView, StyleSheet, Text, View } from "react-native";

const client = createClient("http://127.0.0.1:8000");

export default function App() {
  const [locale, setLocale] = useState<Locale>("en");
  const t = useMemo(() => messagesFor(locale), [locale]);
  const [status, setStatus] = useState(t.landing.subhead);

  return (
    <SafeAreaView style={styles.safe}>
      <StatusBar style="dark" />
      <View style={styles.header}>
        <Text style={styles.brand}>{t.brand}</Text>
        <Pressable
          onPress={() => setLocale(locale === "en" ? "zh-Hans" : "en")}
          style={styles.toggle}
        >
          <Text style={styles.toggleText}>{locale === "en" ? t.language.zh : t.language.en}</Text>
        </Pressable>
      </View>
      <Text style={styles.headline}>{t.landing.headline}</Text>
      <Text style={styles.body}>{status}</Text>
      <Pressable
        style={styles.button}
        onPress={() => {
          client
            .explore({ track: "cc_transfer" })
            .then((result) => {
              setStatus(`${result.institutions.length} · ${result.pathways.length}`);
            })
            .catch(() => setStatus(t.start.error));
        }}
      >
        <Text style={styles.buttonText}>{t.landing.secondaryCta}</Text>
      </Pressable>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#fbfbfd", padding: 24 },
  header: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  brand: { fontSize: 17, fontWeight: "600", color: "#1d1d1f" },
  toggle: { borderWidth: 1, borderColor: "#d2d2d7", borderRadius: 999, paddingHorizontal: 12, paddingVertical: 6 },
  toggleText: { fontSize: 12, color: "#1d1d1f" },
  headline: { marginTop: 48, fontSize: 36, fontWeight: "600", color: "#1d1d1f", letterSpacing: -0.8 },
  body: { marginTop: 16, fontSize: 16, lineHeight: 24, color: "#6e6e73" },
  button: { marginTop: 28, alignSelf: "flex-start", backgroundColor: "#1d1d1f", borderRadius: 999, paddingHorizontal: 18, paddingVertical: 10 },
  buttonText: { color: "#ffffff", fontSize: 14 },
});
