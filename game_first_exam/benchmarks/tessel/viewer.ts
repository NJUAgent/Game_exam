// SPDX-License-Identifier: GPL-3.0-or-later
import { newGame, play, Settings } from "./native";
import { TileDisplay } from "./src/ui/grid/TileDisplay";
import { Tile } from "./src/grid/Tile";
import { AngleUse } from "./src/grid/Shape";
import { S } from "./src/ui/shared/svg";

const {settings, actions} = JSON.parse(document.querySelector("#episode")!.textContent!) as {
    settings: Settings; actions: string[];
};
const board = document.querySelector<SVGSVGElement>("#board")!;
const rack = document.querySelector("#rack")!;
const slider = document.querySelector<HTMLInputElement>("#step")!;
const status = document.querySelector("#status")!;
let game = newGame(settings);
let current = 0;
let timer: ReturnType<typeof setInterval>;

function bounds(svg: SVGSVGElement, tiles: Tile[]) {
    const points = tiles.flatMap(tile => [...tile.polygon.vertices]);
    const xs = points.map(p => p.x * S), ys = points.map(p => p.y * S);
    const x = Math.min(...xs) - 15, y = Math.min(...ys) - 15;
    svg.setAttribute("viewBox", `${x} ${y} ${Math.max(...xs) + 15 - x} ${Math.max(...ys) + 15 - y}`);
}

function show(step: number) {
    if (step < current) {
        game = newGame(settings);
        current = 0;
    }
    while (current < step) play(game, actions[current++]);
    const tiles = [...game.grid.tiles];
    const sites = [...game.grid.placeholders];
    board.replaceChildren(...[...sites, ...tiles].map(tile => new TileDisplay(tile).element));
    bounds(board, [...sites, ...tiles]);
    for (const [index, element] of [...rack.querySelectorAll("svg")].entries()) {
        const slot = game.tileStack.slots[index];
        element.replaceChildren();
        if (!slot) continue;
        const polygon = slot.shape.constructPreferredPolygon(0, 0, game.grid.atlas.scale, AngleUse.StackDisplay);
        const tile = new Tile(slot.shape, polygon, polygon.segment());
        tile.colors = slot.colors;
        element.append(new TileDisplay(tile).element);
        bounds(element, [tile]);
    }
    status.textContent = `Command ${step}/${actions.length} · ${game.points} native points · ${game.tileStack.tilesLeft} tiles left`;
}

slider.max = String(actions.length);
slider.addEventListener("input", () => show(Number(slider.value)));
document.querySelector("#play")!.addEventListener("click", () => {
    clearInterval(timer);
    slider.value = "0";
    show(0);
    timer = setInterval(() => {
        if (Number(slider.value) >= actions.length) return clearInterval(timer);
        slider.value = String(Number(slider.value) + 1);
        show(Number(slider.value));
    }, 250);
});
show(0);
