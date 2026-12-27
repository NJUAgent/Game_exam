// PureScript list and tuple calling conventions for the extracted transformers.
"use strict";

class Nil {}
Nil.value = new Nil();
class Cons {
    constructor(head, tail) {
        this.value0 = head;
        this.value1 = tail;
    }
}
const list = xs => xs.reduceRight((tail, x) => new Cons(x, tail), Nil.value);
function array(xs) {
    const out = [];
    for (; xs instanceof Cons; xs = xs.value1) out.push(xs.value0);
    return out;
}

const Types = {};
for (const color of ["Cyan", "Brown", "Red", "Orange", "Yellow"]) {
    const cube = class {};
    cube.value = new cube();
    Types[color] = cube;
}
Types.eqCube = (x, y) => x === y;
const Data_List_Types = {
    Cons, Nil,
    eqList: eq => (xs, ys) => {
        const a = array(xs), b = array(ys);
        return a.length === b.length && a.every((x, i) => eq(x, b[i]));
    }
};
const Data_List = {
    null: xs => xs instanceof Nil,
    singleton: x => new Cons(x, Nil.value),
    snoc: xs => x => list([...array(xs), x]),
    concatMap: f => xs => list(array(xs).flatMap(x => array(f(x)))),
    concat: xs => list(array(xs).flatMap(array)),
    reverse: xs => list(array(xs).reverse()),
    filter: f => xs => list(array(xs).filter(f)),
    span: f => xs => {
        const prefix = [];
        while (xs instanceof Cons && f(xs.value0)) {
            prefix.push(xs.value0);
            xs = xs.value1;
        }
        return {init: list(prefix), rest: xs};
    },
    partition: f => xs => {
        const a = array(xs);
        return {yes: list(a.filter(f)), no: list(a.filter(x => !f(x)))};
    }
};
const Data_Eq = {eq: f => x => y => f(x, y)};
const Data_Functor = {map: () => f => xs => list(array(xs).map(x => f(x)))};
const Helper = {tuple: x => y => [x, y], fromArray: xs => xs};
const ListHelper = {contains: eq => x => xs => array(xs).some(y => eq(x, y))};
module.exports = {Data_Eq, Data_Functor, Data_List, Data_List_Types, Helper, ListHelper, Types, list, array};
