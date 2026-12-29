module exam_bridge;

import std.algorithm : sum;
import std.conv : to;
import std.exception : enforce;
import std.json : JSONValue;
import std.range : enumerate;
import std.stdio : stdin, stdout, writeln;
import std.string : split, toStringz;
import basics.alleg5;
import basics.cmdargs : Cmdargs, Runmode;
import basics.init : initialize, deinitialize;
import file.filename : VfsFilename;
import file.replay.io : implSaveToFile;
import game.nurse.base;
import graphic.torbit;
import net.ply;
import physics.lixxie.fuse : drawAbilities;
static import graphic.internal;
static import physics.physdraw;

private class ExamNurse : Nurse {
    this(Level level, Replay replay) {
        super(level, replay, new NullEffectSink);
    }

    bool done() { return cs.isSolvedPuzzle || everybodyOutOfLix(); }

    void advance(int ticks) {
        while (ticks-- > 0 && !done()) {
            updateOnce();
            model.applyChangesToLand();
        }
    }

    bool assign(Ac skill, int id) {
        auto tribe = cs.tribes.theSingleTribe;
        if (id < 0 || id >= tribe.lixlen || !tribe.canStillUse(skill)
                || !tribe.lixvec[id].priorityForNewAc(skill).isAssignable)
            return false;
        Ply ply;
        ply.when = Phyu(now + 1);
        ply.skill = skill;
        ply.toWhom = Name(tribe.style, id);
        replay.add(ply);
        advance(1);
        return true;
    }

    void render(Level level, Torbit canvas, string path) {
        auto target = TargetTorbit(canvas);
        al_clear_to_color(level.bgColor);
        auto tribe = cs.tribes.theSingleTribe;
        foreach (gadget; cs.allConstGadgets)
            gadget.draw(now, tribe.style);
        cs.land.albit.drawToTargetTorbit();
        foreach (lix; tribe.lixvec)
            lix.drawAbilities();
        foreach_reverse (lix; tribe.lixvec)
            lix.draw();
        enforce(al_save_bitmap(path.toStringz, canvas.albit), "cannot render exam frame");
    }

    JSONValue state(Level level, bool accepted) {
        auto tribe = cs.tribes.theSingleTribe;
        JSONValue[] lixList;
        foreach (id, lix; tribe.lixvec.enumerate) {
            if (lix.healthy)
                lixList ~= JSONValue([
                    "id": JSONValue(id), "x": JSONValue(lix.foot.x), "y": JSONValue(lix.foot.y),
                    "facing": JSONValue(lix.facingLeft ? "left" : "right"),
                    "activity": JSONValue(lix.ac.to!string),
                ]);
        }
        int[string] skills;
        foreach (Ac skill, count; level.skills)
            if (count > 0)
                skills[acToString(skill)] = tribe.usesLeft(skill);
        return JSONValue([
            "tick": JSONValue(now.u), "saved": JSONValue(tribe.score.lixSaved.raw),
            "in_hatch": JSONValue(tribe.lixInHatch), "out": JSONValue(tribe.lixOut),
            "skills_used": JSONValue(tribe.skillsUsed.byValue.sum),
            "skills": JSONValue(skills), "lix": JSONValue(lixList),
            "solved": JSONValue(cs.isSolvedPuzzle), "done": JSONValue(done()),
            "accepted": JSONValue(accepted),
        ]);
    }
}

// The normal Lix CLI remains available, including its independent --verify.
void runExam(string[] args) {
    enforce(args.length == 4, "expected --exam LEVEL PNG");
    auto levelFile = new VfsFilename(args[2]);
    initialize(new Cmdargs([args[0], "--verify", args[2]]));
    scope (exit) deinitialize();
    graphic.internal.initialize(Runmode.EXPORT_IMAGES);
    physics.physdraw.initialize();
    auto level = new Level(levelFile);
    enforce(level.playable && level.intendedNumberOfPlayers == 1, "invalid exam level");
    auto replay = Replay.newForLevel(levelFile, level.built);
    auto nurse = new ExamNurse(level, replay);
    scope (exit) nurse.dispose();
    auto canvas = new Torbit(Torbit.Cfg(level.topology));
    scope (exit) canvas.dispose();
    auto replayFile = new VfsFilename("./replay.txt");
    implSaveToFile(replay, replayFile, level);

    void emit(bool accepted) {
        if (accepted)
            nurse.render(level, canvas, args[3]);
        writeln("EXAM ", nurse.state(level, accepted).toString());
        stdout.flush();
    }
    emit(true);
    foreach (line; stdin.byLine) {
        auto words = line.split;
        bool accepted = false;
        if (!nurse.done() && words.length == 2 && words[0] == "WAIT") {
            int ticks = words[1].to!int;
            enforce(ticks >= 1 && ticks <= 15);
            nurse.advance(ticks);
            accepted = true;
        } else if (!nurse.done() && words.length == 3 && words[0] == "ASSIGN") {
            Ac skill = stringToAc(words[1].idup);
            accepted = skill.appearsInPanel && nurse.assign(skill, words[2].to!int);
            if (accepted)
                implSaveToFile(replay, replayFile, level);
        }
        emit(accepted);
    }
}
