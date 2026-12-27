import readline from "node:readline";
import {Match} from "./native.mjs";

const match = new Match();
for await (const line of readline.createInterface({input: process.stdin})) {
  const command = JSON.parse(line);
  const data = command.load ? match.load(command.load) : match.step(command.action);
  console.log(JSON.stringify(data));
}
