// Only the collection operations used by the 2016 probability engine.
// Native arrays, finite data objects and numeric location paths suffice.
const by = f => typeof f === 'function' ? f : x => x[f];
const sum = xs => xs.reduce((a, b) => a + b, 0);
const sumBy = (xs, f) => sum(xs.map(by(f)));

function chain(xs) {
  return {
    groupBy: f => chain(xs.reduce((out, x) => {
      (out[f(x)] ??= []).push(x);
      return out;
    }, {})),
    mapValues: f => chain(Object.fromEntries(Object.entries(xs).map(([k, v]) => [k, f(v, k)]))),
    pickBy: f => chain(Object.fromEntries(Object.entries(xs).filter(([k, v]) => f(v, k)))),
    map: f => chain(Object.entries(xs).map(([k, v]) => by(f)(v, k))),
    flatten: () => chain(xs.flat()),
    filter: f => chain(xs.filter(f)),
    sumBy: f => sumBy(xs, f),
    sum: () => sum(xs),
    value: () => xs,
  };
}

export default Object.assign(chain, {
  chain, sum, sumBy, assign: Object.assign, has: Object.hasOwn, values: Object.values,
  toPairs: Object.entries,
  range: n => Array.from({length: n}, (_, i) => i),
  get: (obj, key) => key.split(/[.\[\]]/).filter(Boolean).reduce((a, k) => a?.[k], obj),
  compact: xs => xs.filter(Boolean),
  reduce: (xs, f, seed) => xs.reduce(f, seed),
  forEach: (xs, f) => xs.forEach(f),
  map: (xs, f) => xs.map(by(f)),
  last: xs => xs.at(-1),
  some: (xs, f) => xs.some(by(f)),
});
