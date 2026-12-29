// SPDX-License-Identifier: GPL-3.0-or-later
import { Game, gameFromSerializedSettings } from "./src/game/Game";
import { rotateArray } from "./src/geom/arrays";
import { Tile } from "./src/grid/Tile";
import { SetupCatalog } from "./src/saveGames";

export type Settings = {
    atlas: string;
    colors: string;
    seed: number;
};

export function newGame(settings: Settings) {
    return new Game(gameFromSerializedSettings(SetupCatalog, {
        ...settings, segments: 0, uniqueTileColors: false, rules: "same", scorer: "shape",
    })!);
}

function geometry(tile: Tile) {
    return {
        shape: tile.shape.name,
        vertices: tile.polygon.vertices.map(({x, y}) => [Math.round(x * 1e6), Math.round(y * 1e6)]),
    };
}

export function observation(game: Game) {
    return {
        points: game.points,
        remaining_tiles: game.tileStack.tilesLeft,
        tiles: [...game.grid.tiles].map(tile => ({...geometry(tile), colors: tile.colors})),
        sites: [...game.grid.placeholders].map(geometry),
        slots: game.tileStack.slots.map(slot => slot ? {
            shape: slot.shape.name, colors: slot.colors, rotations: slot.shape.rotationalSymmetries,
        } : null),
    };
}

export function play(game: Game, action: string) {
    if (action === "CYCLE") {
        if (!game.tileStack.tilesOnStack) return false;
        game.rotateTileStack();
        return true;
    }
    const [, s, p, r] = action.split(" ");
    const slot = game.tileStack.slots[Number(s)];
    const site = [...game.grid.placeholders][Number(p)];
    return !!(slot && site && slot.shape === site.shape
        && slot.shape.rotationalSymmetries.includes(Number(r))
        && game.placeColors(rotateArray(slot.colors, Number(r)), site, Number(s)));
}
