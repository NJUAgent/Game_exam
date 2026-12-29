// SPDX-License-Identifier: GPL-2.0-or-later
// Line-delimited JSON for the trusted simulator, backed by upstream PlayField.
#include "fielditem.h"
#include "levelset.h"
#include "molecule.h"

#include <KLocalizedString>
#include <QApplication>
#include <QBuffer>
#include <QImage>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QPainter>
#include <QTimeLine>

#include <iostream>
#include <map>
#include <string>

class GameExamBridge : public PlayField
{
public:
    explicit GameExamBridge(const LevelData *level) : PlayField(nullptr), level(level)
    {
        // This command-driven process does not run a GUI event loop.
        renderer()->setStrategyEnabled(KGameRenderer::UseRenderingThreads, false);
        resize(800, 600);
        setLevelData(level);
    }

    // Only positions and the move counter are needed: neither mode exposes undo.
    // Keep one Qt scene even if the player visits all levels.
    void selectLevel(const LevelData *next, bool restart)
    {
        if (!isLevelFinished() && m_numMoves > 0) {
            auto &saved = snapshots[level];
            saved.positions.clear();
            for (const auto *item : m_atoms)
                saved.positions.append(QPoint(item->fieldX(), item->fieldY()));
            saved.moves = m_numMoves;
        } else {
            snapshots.erase(level);
        }
        level = next;
        setLevelData(level);
        if (restart)
            snapshots.erase(level);
        const auto saved = snapshots.find(level);
        if (saved != snapshots.end()) {
            for (int i = 0; i < m_atoms.size(); ++i) {
                const auto &pos = saved->second.positions.at(i);
                m_atoms.at(i)->setFieldXY(pos.x(), pos.y());
            }
            m_numMoves = saved->second.moves;
            updateFieldItems();
            updateArrows();
        }
    }

    void slide(int x, int y, Direction direction)
    {
        if (isLevelFinished())
            return;
        for (int index = 0; index < m_atoms.size(); ++index) {
            const auto *item = m_atoms.at(index);
            if (item->fieldX() == x && item->fieldY() == y) {
                m_selIdx = index;
                updateArrows();
                moveSelectedAtom(direction);
                if (isAnimating()) {
                    // Pass through Qt's regular frameChanged signal and native move completion.
                    m_atomTimeLine->setCurrentTime(m_atomTimeLine->duration());
                    m_atomTimeLine->stop();
                }
                return;
            }
        }
    }

    QJsonObject observation() const
    {
        QStringList rows;
        for (int y = 0; y < FIELD_SIZE; ++y) {
            QString row;
            for (int x = 0; x < FIELD_SIZE; ++x)
                row += level->containsWallAt(x, y) ? '#' : '.';
            rows.append(row);
        }
        for (const auto *item : m_atoms)
            rows[item->fieldY()][item->fieldX()] = QLatin1Char(int2atom(item->atomNum()));

        const auto *molecule = level->molecule();
        QJsonArray goal;
        for (int y = 0; y < molecule->height(); ++y) {
            QString row;
            for (int x = 0; x < molecule->width(); ++x)
                row += QLatin1Char(int2atom(molecule->getAtom(x, y)));
            goal.append(row);
        }
        return {{"board", QJsonArray::fromStringList(rows)}, {"target", goal},
                {"moves", m_numMoves}, {"solved", isLevelFinished()}};
    }

    QString picture()
    {
        // Fade-in is cosmetic. Capturing settled arrows makes frames independent of wall time.
        for (auto *arrow : {m_upArrow, m_downArrow, m_leftArrow, m_rightArrow})
            static_cast<QGraphicsItem *>(arrow)->setOpacity(1.0);
        QImage image(800, 600, QImage::Format_RGB888);
        image.fill(Qt::black);
        QPainter painter(&image);
        render(&painter);
        painter.end();
        QByteArray png;
        QBuffer buffer(&png);
        buffer.open(QIODevice::WriteOnly);
        image.save(&buffer, "PNG");
        return QString::fromLatin1(png.toBase64());
    }

private:
    const LevelData *level;
    struct Snapshot {
        QList<QPoint> positions;
        int moves;
    };
    std::map<const LevelData *, Snapshot> snapshots;
};

int main(int argc, char **argv)
{
    QApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("katomic"));
    KLocalizedString::setApplicationDomain("katomic");
    LevelSet levels;
    if (argc != 2 || !levels.load(QStringLiteral("default_levels")))
        return 1;
    const int number = QString::fromLatin1(argv[1]).toInt();
    if (number < 1 || number > levels.levelCount())
        return 1;
    const auto *level = levels.levelData(number);
    if (!level)
        return 1;
    GameExamBridge field(level);
    auto reply = [&field] {
        const QJsonObject result = {{"observation", field.observation()}, {"png", field.picture()}};
        std::cout << QJsonDocument(result).toJson(QJsonDocument::Compact).constData() << std::endl;
    };
    reply();
    std::string line;
    while (std::getline(std::cin, line)) {
        const auto action = QJsonDocument::fromJson(QByteArray::fromStdString(line)).array();
        if (action.size() == 2 && action[1].isBool()) {
            const int target = action[0].toInt();
            if (target < 1 || target > levels.levelCount() || !levels.levelData(target))
                return 2;
            field.selectLevel(levels.levelData(target), action[1].toBool());
            reply();
            continue;
        }
        if (action.size() != 3)
            return 2;
        const auto x = action[0].toInt(-1), y = action[1].toInt(-1), direction = action[2].toInt(-1);
        if (x < 0 || x >= FIELD_SIZE || y < 0 || y >= FIELD_SIZE || direction < 0 || direction > 3)
            return 2;
        field.slide(x, y, static_cast<PlayField::Direction>(direction));
        reply();
    }
}
