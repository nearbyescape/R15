import { useColorScheme } from "react-native";

const light = { ink: "#121319", body: "#494B57", muted: "#8A8C97", line: "#ECECEF", canvas: "#F6F7F4", card: "#FFFFFF",
  soft: "#F3F4F0", lime: "#C8EE55", limeDeep: "#9FC72A", gain: "#0A7A45", gainSoft: "#E3F5E9", loss: "#C0193F",
  lossSoft: "#FDE8EC", info: "#2350BE", hero: "#121319" };
const dark = { ...light, ink: "#F3F4F6", body: "#C3C5CF", muted: "#8B8E9A", line: "#262833", canvas: "#0C0D11", card: "#14151B",
  soft: "#1B1D25", gain: "#3FD28A", gainSoft: "#0F2A1D", loss: "#FF5D7D", lossSoft: "#2C1219", info: "#7AA2FF", hero: "#17181F" };
export type Theme = typeof light;
export const useTheme = (): Theme => (useColorScheme() === "dark" ? dark : light);
export const font = { regular: "Manrope_500Medium", semibold: "Manrope_600SemiBold", bold: "Manrope_700Bold", black: "Manrope_800ExtraBold" };
