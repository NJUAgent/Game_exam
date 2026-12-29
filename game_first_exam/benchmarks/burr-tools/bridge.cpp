// SPDX-License-Identifier: GPL-2.0-or-later
// Use native collision checks without exposing the solver.
#include "lib/assembly.h"
#include "lib/gridtype.h"
#include "lib/movementcache.h"
#include "lib/problem.h"
#include "lib/puzzle.h"
#include "lib/rotationgeometry.h"
#include "lib/solution.h"
#include "lib/symmetries.h"
#include "lib/voxel.h"
#include "tools/gzstream.h"
#include "tools/xml.h"
#include "uicore/camera.h"
#include "uicore/vectorexport.h"

#include <array>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <sstream>
#include <stdexcept>

using Point = std::array<int, 3>;

struct Piece {
    const voxel_c *base;
    Point hot;
    unsigned char orientation;
    std::vector<rotationGeometry::cell_t> cells;
    btui::ShapeMesh mesh;
};

Piece makePiece(const gridType_c &grid, const voxel_c *base, unsigned char orientation, unsigned id) {
    std::unique_ptr<voxel_c> shape(grid.getVoxel(base));
    if (!shape->transform(orientation)) throw std::runtime_error("invalid native orientation");
    Piece piece{base, {shape->getHx(), shape->getHy(), shape->getHz()}, orientation, {}, {}};
    for (unsigned j = 0; j < shape->getXYZ(); ++j) if (shape->isFilled(j)) {
        unsigned x, y, z;
        shape->indexToXYZ(j, &x, &y, &z);
        piece.cells.push_back({int(x), int(y), int(z)});
    }
    btui::MeshOptions options;
    options.piece = btui::pieceColor(id);
    piece.mesh = btui::buildShapeMesh(*shape, options);
    return piece;
}

void writePiece(const Piece &piece, const Point &origin) {
    std::cout << "{\"origin\":[" << origin[0] << ',' << origin[1] << ',' << origin[2] << "],\"voxels\":[";
    bool first = true;
    for (const auto &cell : piece.cells) {
        if (!first) std::cout << ',';
        first = false;
        std::cout << '[' << cell.x << ',' << cell.y << ',' << cell.z << ']';
    }
    std::cout << "]}";
}

int main(int argc, char **argv) try {
    if (argc != 3) return 2;
    igzstream stream(argv[1]);
    if (!stream) throw std::runtime_error("cannot open native puzzle");
    xmlParser_c parser(stream);
    puzzle_c puzzle(parser);
    const auto &problem = *puzzle.getProblem(0);
    const auto &assembly = *problem.getSavedSolution(0)->getAssembly();
    const auto &grid = *puzzle.getGridType();
    auto cache = grid.getMovementCache(problem);
    std::vector<Piece> pieces;
    if (grid.getType() != gridType_c::GT_BRICKS)
        throw std::runtime_error("not a native cubic puzzle");
    std::cout << '[';
    for (unsigned i = 0; i < assembly.placementCount(); ++i) {
        if (!assembly.isPlaced(i)) throw std::runtime_error("expected all pieces placed");
        auto piece = makePiece(grid, problem.getPartShape(problem.getPartIdToPieceId(i)),
                               assembly.getTransformation(i), i);
        Point origin{assembly.getX(i), assembly.getY(i), assembly.getZ(i)};
        for (unsigned axis = 0; axis < 3; ++axis) origin[axis] -= piece.hot[axis];
        if (i) std::cout << ',';
        writePiece(piece, origin);
        pieces.push_back(std::move(piece));
    }
    std::cout << ']' << std::endl;

    for (std::string line; std::getline(std::cin, line);) {
        std::istringstream input(line);
        std::string command;
        input >> command;
        if (command == "gap") {
            // Native getMoValue gives how far the first part can move towards
            // the second along +axis (reverse the pair for a negative slide).
            unsigned axis, count, gap = 32000;
            input >> axis >> count;
            for (unsigned k = 0; k < count; ++k) {
                unsigned a, b;
                Point delta;
                input >> a >> b >> delta[0] >> delta[1] >> delta[2];
                const auto &first = pieces.at(a), &second = pieces.at(b);
                for (int d = 0; d < 3; ++d) delta[d] += second.hot[d] - first.hot[d];
                unsigned gaps[3];
                cache->getMoValue(delta[0], delta[1], delta[2], first.orientation, second.orientation, a, b, gaps);
                gap = std::min(gap, gaps[axis]);
            }
            std::cout << gap << std::endl;
        } else if (command == "turn" || command == "check-turn") {
            using namespace rotationGeometry;
            unsigned axis, sense, inverse, pathSize;
            int u, v;
            input >> axis >> sense >> inverse >> u >> v >> pathSize;
            Point pivot;
            pivotOf(axis, u, v, &pivot[0], &pivot[1], &pivot[2]);
            path_t path{{0, 0, 0}};
            for (unsigned k = 0; k < pathSize; ++k) {
                pose_t pose;
                input >> pose.theta >> pose.du >> pose.dv;
                pose.theta *= std::numbers::pi / 180;
                path.push_back(pose);
            }
            path.push_back({(sense ? -0.5 : 0.5) * std::numbers::pi, 0, 0});
            std::vector<cell_t> cells[2];
            std::vector<unsigned> ids[2];
            std::vector<std::vector<cell_t>> placed(pieces.size());
            std::vector<std::pair<unsigned, Point>> moving;
            for (int stationary = 0; stationary <= 1; ++stationary) {
                unsigned count;
                input >> count;
                for (unsigned k = 0; k < count; ++k) {
                    unsigned id;
                    Point origin;
                    input >> id >> origin[0] >> origin[1] >> origin[2];
                    ids[stationary].push_back(id);
                    for (const auto &c : pieces.at(id).cells)
                        placed[id].push_back({c.x+origin[0], c.y+origin[1], c.z+origin[2]});
                    cells[stationary].insert(cells[stationary].end(), placed[id].begin(), placed[id].end());
                    if (!stationary) moving.emplace_back(id, origin);
                }
            }
            const auto model = puzzle.getRotationModel();
            if (!model) throw std::runtime_error("no native rotation model");
            // The opposite subset following a path certifies the selected subset
            // following its inverse, with the same relative geometry throughout.
            planarScene_c scene(cells[inverse], cells[1 - inverse], axis, pivot[0], pivot[1], pivot[2], *model);
            planarScene_c::pathWitness_t witness{};
            const auto verdict = scene.certifyPath(path, &witness);
            if (verdict != PATH_CLEAR) {
                const bool endpoint = verdict == PATH_BLOCKED && scene.clearance(path.back()) < 0;
                if (endpoint) witness = {path.size() - 2, 1.0, path.back()};
                const char *kind = endpoint ? "end_overlap" : verdict == PATH_BLOCKED ? "path_collision" : "uncertified";
                std::cout << std::setprecision(17) << "{\"kind\":\"" << kind << "\",\"segment\":" << witness.segment
                          << ",\"segment_fraction\":" << witness.fraction
                          << ",\"angle_deg\":" << (inverse ? -1 : 1) * witness.pose.theta * 180 / std::numbers::pi;
                if (verdict == PATH_BLOCKED) {
                    for (unsigned a : ids[0]) {
                        bool found = false;
                        for (unsigned b : ids[1]) {
                            const planarScene_c pair(placed[inverse ? b : a], placed[inverse ? a : b],
                                                     axis, pivot[0], pivot[1], pivot[2], *model);
                            if (pair.clearance(witness.pose) >= 0) continue;
                            std::cout << ",\"moving_piece\":" << a << ",\"blocking_piece\":" << b;
                            found = true;
                            break;
                        }
                        if (found) break;
                    }
                }
                std::cout << '}' << std::endl;
                continue;
            }
            if (command == "check-turn") {
                std::cout << "null" << std::endl;
                continue;
            }
            sense ^= inverse;
            auto rotation = quarterTurnTrans(axis, sense);
            std::cout << '[';
            bool first = true;
            for (auto [id, position] : moving) {
                auto &piece = pieces.at(id);
                for (unsigned d = 0; d < 3; ++d) position[d] += piece.hot[d];
                turnAbout(&position[0], &position[1], &position[2], pivot[0], pivot[1], pivot[2], axis, sense);
                piece = makePiece(grid, piece.base, grid.getSymmetries()->transAdd(piece.orientation, rotation), id);
                for (unsigned d = 0; d < 3; ++d) position[d] -= piece.hot[d];
                if (!first) std::cout << ',';
                first = false;
                writePiece(piece, position);
            }
            std::cout << ']' << std::endl;
        } else if (command == "frame") {
            unsigned count;
            input >> count;
            // Lay independent groups out in panels using the original 3D mesh and vector renderer.
            const int cols = count <= 3 ? count : 4;
            const int rows = (count + cols - 1) / cols;
            const float size = std::min(760.0f / cols, 440.0f / rows);
            btui::VectorPage page{800, 480, {}};
            page.prims.push_back({btui::VectorPrimitive::Kind::Polygon,
                {0,0,800,0,800,480,0,480}, .96f, .97f, .98f, 1.0f});
            for (unsigned group = 0; group < count; ++group) {
                unsigned n;
                input >> n;
                btui::ShapeMesh scene;
                for (unsigned j = 0; j < n; ++j) {
                    unsigned id;
                    Point origin;
                    input >> id >> origin[0] >> origin[1] >> origin[2];
                    for (auto vertex : pieces.at(id).mesh.opaque) {
                        for (int d = 0; d < 3; ++d) vertex.pos[d] += origin[d];
                        scene.opaque.push_back(vertex);
                    }
                }
                btui::Vec3 lo{1e6f, 1e6f, 1e6f}, hi = -lo;
                for (const auto &v : scene.opaque) {
                    lo = {std::min(lo.x,v.pos[0]), std::min(lo.y,v.pos[1]), std::min(lo.z,v.pos[2])};
                    hi = {std::max(hi.x,v.pos[0]), std::max(hi.y,v.pos[1]), std::max(hi.z,v.pos[2])};
                }
                btui::Camera camera;
                camera.setViewport(size, size);
                camera.setScene((hi + lo) * .5f, btui::length(hi - lo) * .55f);
                camera.setProjection(btui::Camera::Projection::Orthographic);
                btui::VectorInput in;
                in.mesh = &scene;
                in.view = camera.viewMatrix();
                in.projection = camera.projectionMatrix();
                in.width = in.height = size;
                for (auto &primitive : btui::projectScene(in).prims) {
                    for (unsigned i = 0; i < primitive.xy.size(); i += 2) {
                        primitive.xy[i] += (800 - cols * size) / 2 + (group % cols) * size;
                        primitive.xy[i+1] += (480 - rows * size) / 2 + (group / cols) * size;
                    }
                    page.prims.push_back(std::move(primitive));
                }
            }
            std::ofstream file(argv[2]);
            file << btui::writeVector(page, btui::VectorFormat::SVG, "");
            file.close();
            if (!file) throw std::runtime_error("unable to write native frame");
            std::cout << "ok" << std::endl;
        } else {
            return 2;
        }
    }
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
