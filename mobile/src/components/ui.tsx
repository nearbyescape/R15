import { ReactNode, useEffect, useRef } from "react";
import { Pressable, StyleProp, Text, TextProps, TextStyle, View, ViewStyle } from "react-native";
import Animated, { interpolateColor, useAnimatedStyle, useSharedValue, withRepeat, withSequence, withSpring, withTiming } from "react-native-reanimated";
import { font, useTheme } from "../theme";

export function T({ w = "regular", size = 14, color, style, ...p }: TextProps & { w?: keyof typeof font; size?: number; color?: string }) {
  const t = useTheme();
  return <Text {...p} style={[{ fontFamily: font[w], fontSize: size, color: color ?? t.ink, fontVariant: ["tabular-nums"] }, style as StyleProp<TextStyle>]} />;
}

export function Card({ children, style }: { children: ReactNode; style?: StyleProp<ViewStyle> }) {
  const t = useTheme();
  return <View style={[{ backgroundColor: t.card, borderRadius: 22, borderWidth: 1, borderColor: t.line, shadowColor: "#121319", shadowOpacity: 0.06, shadowRadius: 16, shadowOffset: { width: 0, height: 8 }, elevation: 2 }, style]}>{children}</View>;
}

export function Pill({ label, bg, color, style }: { label: string; bg: string; color: string; style?: StyleProp<ViewStyle> }) {
  return <View style={[{ backgroundColor: bg, borderRadius: 999, paddingHorizontal: 10, paddingVertical: 4, alignSelf: "flex-start" }, style]}><T w="black" size={11} color={color}>{label}</T></View>;
}

/** Pressable that springs down on touch. */
export function Press({ onPress, children, style, disabled }: { onPress?: () => void; children: ReactNode; style?: StyleProp<ViewStyle>; disabled?: boolean }) {
  const s = useSharedValue(1);
  const a = useAnimatedStyle(() => ({ transform: [{ scale: s.value }] }));
  return (
    <Pressable disabled={disabled} onPress={onPress} onPressIn={() => (s.value = withSpring(0.95, { damping: 15, stiffness: 400 }))} onPressOut={() => (s.value = withSpring(1))}>
      <Animated.View style={[style, a, disabled && { opacity: 0.6 }]}>{children}</Animated.View>
    </Pressable>
  );
}

export function LiveDot({ color }: { color: string }) {
  const s = useSharedValue(1);
  useEffect(() => { s.value = withRepeat(withTiming(2.4, { duration: 1400 }), -1, false); }, [s]);
  const ring = useAnimatedStyle(() => ({ transform: [{ scale: s.value }], opacity: 1 - (s.value - 1) / 1.4 }));
  return (
    <View style={{ width: 10, height: 10, alignItems: "center", justifyContent: "center" }}>
      <Animated.View style={[{ position: "absolute", width: 8, height: 8, borderRadius: 4, backgroundColor: color }, ring]} />
      <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: color }} />
    </View>
  );
}

/** Price that flashes green/red when it ticks. */
export function Flash({ value, text, size = 16, w = "black" as keyof typeof font }: { value: number; text: string; size?: number; w?: keyof typeof font }) {
  const t = useTheme();
  const prev = useRef(value);
  const p = useSharedValue(0);
  useEffect(() => {
    const d = value > prev.current ? 1 : value < prev.current ? -1 : 0;
    prev.current = value;
    if (d) p.value = withSequence(withTiming(d, { duration: 80 }), withTiming(0, { duration: 420 }));
  }, [value, p]);
  const a = useAnimatedStyle(() => ({ backgroundColor: interpolateColor(p.value, [-1, 0, 1], [t.lossSoft, "transparent", t.gainSoft]), borderRadius: 8, paddingHorizontal: 3 }));
  return <Animated.View style={a}><T w={w} size={size}>{text}</T></Animated.View>;
}
