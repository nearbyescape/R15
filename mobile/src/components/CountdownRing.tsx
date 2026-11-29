import { useEffect, useState } from "react";
import { View } from "react-native";
import Animated, { useAnimatedProps, useSharedValue, withTiming } from "react-native-reanimated";
import Svg, { Circle } from "react-native-svg";
import { BAR_SECONDS } from "../config";
import { T } from "./ui";

const AC = Animated.createAnimatedComponent(Circle);

export function CountdownRing({ size = 96 }: { size?: number }) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 500); return () => clearInterval(t); }, []);
  const s = now / 1000, next = Math.ceil(s / BAR_SECONDS) * BAR_SECONDS, left = next - s;
  const frac = useSharedValue(0);
  useEffect(() => { frac.value = withTiming(1 - left / BAR_SECONDS, { duration: 500 }); }, [left, frac]);
  const R = size / 2 - 7, C = 2 * Math.PI * R;
  const ap = useAnimatedProps(() => ({ strokeDashoffset: C * (1 - frac.value) }));
  const h = Math.floor(left / 3600), m = Math.floor((left % 3600) / 60), sec = Math.floor(left % 60);
  return (
    <View style={{ width: size, height: size, alignItems: "center", justifyContent: "center" }}>
      <Svg width={size} height={size} style={{ position: "absolute", transform: [{ rotate: "-90deg" }] }}>
        <Circle cx={size / 2} cy={size / 2} r={R} stroke="rgba(255,255,255,0.12)" strokeWidth={9} fill="none" />
        <AC cx={size / 2} cy={size / 2} r={R} stroke="#C8EE55" strokeWidth={9} fill="none" strokeLinecap="round" strokeDasharray={`${C}`} animatedProps={ap} />
      </Svg>
      <T w="black" size={15} color="#fff">{`${h}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`}</T>
    </View>
  );
}
