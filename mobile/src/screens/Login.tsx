import { useCallback, useEffect, useState } from "react";
import { Image, KeyboardAvoidingView, Platform, Pressable, ScrollView, TextInput, View } from "react-native";
import Animated, { FadeInDown, FadeInUp, FadeOutDown, ZoomIn } from "react-native-reanimated";
import { get, send } from "../api";
import { Press, T } from "../components/ui";
import { saveToken } from "../session";
import { font, useTheme } from "../theme";

export function Login({ onSignedIn }: { onSignedIn: () => void }) {
  const t = useTheme();
  const [mode, setMode] = useState<"login" | "join">("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [invite, setInvite] = useState("");
  const [cap, setCap] = useState<{ id: string; image: string } | null>(null);
  const [code, setCode] = useState("");
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ text: string; ok?: boolean } | null>(null);
  const refresh = useCallback(() => { setCode(""); get<{ id: string; image: string }>("/api/auth/captcha").then(setCap).catch(() => setMsg({ text: "Can't reach the KorouX server." })); }, []);
  useEffect(() => { refresh(); }, [refresh, mode]);
  const input = { backgroundColor: t.soft, borderRadius: 16, borderWidth: 1, borderColor: t.line, paddingHorizontal: 16, paddingVertical: 13, fontFamily: font.semibold, fontSize: 15, color: t.ink, marginTop: 6 };
  const label = (s: string) => <T w="bold" size={11} color={t.muted} style={{ marginTop: 14, letterSpacing: 0.8 }}>{s.toUpperCase()}</T>;

  const login = async () => {
    setBusy(true); setMsg(null);
    try {
      const r = await send<{ token: string }>("/api/auth/login", "POST", { username, password, captcha_id: cap?.id, captcha: code, ready });
      await saveToken(r.token);
      onSignedIn();
    } catch (e) { setMsg({ text: (e as Error).message }); refresh(); } finally { setBusy(false); }
  };
  const join = async () => {
    if (password !== password2) { setMsg({ text: "Passwords don't match." }); return; }
    setBusy(true); setMsg(null);
    try {
      await send("/api/auth/join", "POST", { code: invite, username, password, captcha_id: cap?.id, captcha: code });
      setMode("login"); setMsg({ text: "Account created. Please sign in.", ok: true });
    } catch (e) { setMsg({ text: (e as Error).message }); refresh(); } finally { setBusy(false); }
  };

  return (
    <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined} style={{ flex: 1 }}>
      <ScrollView contentContainerStyle={{ flexGrow: 1, justifyContent: "center", padding: 20 }} keyboardShouldPersistTaps="handled">
        <Animated.View entering={FadeInUp.duration(600)} style={{ alignItems: "center", marginBottom: 22 }}>
          <Image source={require("../../assets/logo-black.png")} style={{ width: 230, height: 46, tintColor: t.ink }} resizeMode="contain" />
          <T w="black" size={24} style={{ marginTop: 22 }}>{mode === "login" ? "Welcome back" : "Join with invite"}</T>
          <T color={t.body} style={{ marginTop: 4 }}>{mode === "login" ? "Sign in to your private trading desk" : "Create your account with your invite code"}</T>
        </Animated.View>
        <Animated.View entering={FadeInDown.delay(150).springify().damping(18)} style={{ backgroundColor: t.card, borderRadius: 26, padding: 20, borderWidth: 1, borderColor: t.line }}>
          {mode === "join" && <>{label("Invite code")}<TextInput value={invite} onChangeText={(v) => setInvite(v.toUpperCase())} placeholder="KX-XXXX-XXXX-XXXX" placeholderTextColor={t.muted} autoCapitalize="characters" style={input} /></>}
          {label("User ID")}
          <TextInput value={username} onChangeText={setUsername} autoCapitalize="none" autoCorrect={false} textContentType="username" style={input} />
          {label("Password")}
          <TextInput value={password} onChangeText={setPassword} secureTextEntry textContentType={mode === "login" ? "password" : "newPassword"} style={input} />
          {mode === "join" && <>{label("Repeat password")}<TextInput value={password2} onChangeText={setPassword2} secureTextEntry style={input} /></>}
          {label("Security check")}
          <View style={{ flexDirection: "row", alignItems: "center", gap: 10, marginTop: 6 }}>
            <Pressable onPress={refresh} accessibilityLabel="New captcha">
              {cap ? <Animated.Image key={cap.id} entering={ZoomIn.duration(250)} source={{ uri: cap.image }} style={{ width: 200, height: 64, borderRadius: 14 }} /> : <View style={{ width: 200, height: 64, borderRadius: 14, backgroundColor: t.soft }} />}
            </Pressable>
            <T size={12} color={t.muted} style={{ flex: 1 }}>Tap the image for a new one</T>
          </View>
          <TextInput value={code} onChangeText={(v) => setCode(v.toUpperCase().slice(0, 5))} placeholder="Type the 5 characters" placeholderTextColor={t.muted}
            autoCapitalize="characters" autoCorrect={false} style={[input, { letterSpacing: 4, fontFamily: font.black }]} />

          {mode === "login" ? (
            <>
              <Press onPress={() => setReady((r) => !r)} style={{ flexDirection: "row", alignItems: "center", gap: 12, marginTop: 16, padding: 14, borderRadius: 18, backgroundColor: ready ? "#121319" : t.soft, borderWidth: 1, borderColor: ready ? "#121319" : t.line }}>
                <View style={{ width: 24, height: 24, borderRadius: 8, borderWidth: 2, borderColor: ready ? t.lime : t.muted, backgroundColor: ready ? t.lime : "transparent", alignItems: "center", justifyContent: "center" }}>
                  {ready && <T w="black" size={14} color="#121319">✓</T>}
                </View>
                <View style={{ flex: 1 }}>
                  <T w="black" size={15} color={ready ? "#fff" : t.ink}>Are you ready for the trade?</T>
                  <T size={12} color={ready ? "rgba(255,255,255,0.7)" : t.muted}>I will follow the stops and size every order as shown.</T>
                </View>
              </Press>
              {ready && (
                <Animated.View entering={FadeInDown.springify().damping(14)} exiting={FadeOutDown.duration(150)}>
                  <Press onPress={login} disabled={busy || code.length < 5 || !username || !password} style={{ marginTop: 14, backgroundColor: t.lime, borderRadius: 999, paddingVertical: 16, alignItems: "center" }}>
                    <T w="black" size={16} color="#121319">{busy ? "Signing in…" : "Log in"}</T>
                  </Press>
                </Animated.View>
              )}
            </>
          ) : (
            <Press onPress={join} disabled={busy} style={{ marginTop: 16, backgroundColor: "#121319", borderRadius: 999, paddingVertical: 16, alignItems: "center" }}>
              <T w="black" size={16} color="#fff">{busy ? "Creating…" : "Create account"}</T>
            </Press>
          )}
          {msg && <Animated.View entering={FadeInDown} style={{ marginTop: 12, padding: 12, borderRadius: 14, backgroundColor: msg.ok ? t.gainSoft : t.lossSoft }}><T w="semibold" color={msg.ok ? t.gain : t.loss}>{msg.text}</T></Animated.View>}
        </Animated.View>
        <Pressable onPress={() => { setMode(mode === "login" ? "join" : "login"); setMsg(null); }} style={{ marginTop: 18, alignItems: "center" }}>
          <T color={t.body}>{mode === "login" ? "Have an invite code? " : "Already have an account? "}<T w="black">{mode === "login" ? "Join with invite" : "Sign in"}</T></T>
        </Pressable>
        <T size={11} color={t.muted} style={{ textAlign: "center", marginTop: 20 }}>Private platform · access by invitation only</T>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}
