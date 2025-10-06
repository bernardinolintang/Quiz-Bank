// Attempt to load optional PostCSS plugins (tailwindcss/autoprefixer).
// If they're not installed (during a temporary dev setup) we skip them
// so Vite can start without failing.
const plugins = {};
try {
  // eslint-disable-next-line global-require, import/no-extraneous-dependencies
  require.resolve('tailwindcss');
  plugins.tailwindcss = {};
} catch (e) {
  // tailwindcss not installed — skip
}

try {
  // eslint-disable-next-line global-require, import/no-extraneous-dependencies
  require.resolve('autoprefixer');
  plugins.autoprefixer = {};
} catch (e) {
  // autoprefixer not installed — skip
}

module.exports = {
  plugins,
};
