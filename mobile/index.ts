import { registerRootComponent } from 'expo';

// Safety net for older JS engines: Array.prototype.at is used across the app.
if (!(Array.prototype as any).at) {
  Object.defineProperty(Array.prototype, 'at', { configurable: true, writable: true,
    value: function (this: unknown[], n: number) { n = Math.trunc(n) || 0; if (n < 0) n += this.length; return this[n]; } });
}

import App from './App';

// registerRootComponent calls AppRegistry.registerComponent('main', () => App);
// It also ensures that whether you load the app in Expo Go or in a native build,
// the environment is set up appropriately
registerRootComponent(App);
