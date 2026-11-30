import { Component, ReactNode } from "react";
import { Pressable, ScrollView, Text, View } from "react-native";
import { reportError } from "../crash";

/** Plain (system font, fixed colours) so it renders even when fonts or theme are the problem. */
export function CrashScreen({ error, onRetry, onSignOut }: { error: Error; onRetry: () => void; onSignOut?: () => void }) {
  return (
    <View style={{ flex: 1, backgroundColor: "#121319", padding: 24, paddingTop: 64 }}>
      <Text style={{ color: "#C8EE55", fontSize: 13, fontWeight: "800", letterSpacing: 1 }}>KOROUX</Text>
      <Text style={{ color: "#fff", fontSize: 24, fontWeight: "800", marginTop: 10 }}>Something went wrong</Text>
      <Text style={{ color: "rgba(255,255,255,0.7)", fontSize: 14, marginTop: 8, lineHeight: 20 }}>
        The error below was sent to your KorouX server (admin page → Sign-ins and admin events). Tap Try again; if it keeps happening, send a screenshot of this screen.
      </Text>
      <ScrollView style={{ marginTop: 16, flex: 1, backgroundColor: "rgba(255,255,255,0.06)", borderRadius: 14, padding: 12 }}>
        <Text selectable style={{ color: "#FF8DA1", fontSize: 13, fontWeight: "700" }}>{`${error.name}: ${error.message}`}</Text>
        <Text selectable style={{ color: "rgba(255,255,255,0.55)", fontSize: 11, marginTop: 8 }}>{String(error.stack ?? "").slice(0, 1500)}</Text>
      </ScrollView>
      <Pressable onPress={onRetry} style={{ marginTop: 16, backgroundColor: "#C8EE55", borderRadius: 999, paddingVertical: 14, alignItems: "center" }}>
        <Text style={{ color: "#121319", fontWeight: "800", fontSize: 15 }}>Try again</Text>
      </Pressable>
      {onSignOut ? <Pressable onPress={onSignOut} style={{ marginTop: 10, paddingVertical: 12, alignItems: "center" }}>
        <Text style={{ color: "rgba(255,255,255,0.7)", fontWeight: "700" }}>Sign out</Text>
      </Pressable> : null}
    </View>
  );
}

export class ErrorBoundary extends Component<{ children: ReactNode; where: string; onSignOut?: () => void }, { error: Error | null }> {
  state = { error: null as Error | null };
  static getDerivedStateFromError(error: Error) { return { error }; }
  componentDidCatch(error: Error) { reportError(error, this.props.where); }
  render() {
    return this.state.error
      ? <CrashScreen error={this.state.error} onRetry={() => this.setState({ error: null })} onSignOut={this.props.onSignOut} />
      : this.props.children;
  }
}
