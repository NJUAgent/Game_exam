import readline from "node:readline";
import {run} from "./native.mjs";
const id = process.argv[2];
console.log(JSON.stringify(run(id)));
for await (const line of readline.createInterface({input: process.stdin})) {
  const data = run(id, JSON.parse(line));
  console.log(JSON.stringify(data));
}
