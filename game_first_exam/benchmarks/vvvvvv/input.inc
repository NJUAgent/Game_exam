// Game Exam input bridge for VVVVVV 2.3.6 (modified local Make & Play build).
// Invoked once at the native gameplay input boundary, before movement is applied.
{
    const int pi = obj.getplayer();
    if (pi >= 0 && pi < (int)obj.entities.size()) {
        const entclass& p = obj.entities[pi];
        printf("EXAM %d %d %.4f %.4f %d %d %d %d %d %d",
            p.xp, p.yp, p.vx, p.vy, p.onground, p.onroof, game.gravitycontrol,
            game.deathseq, game.trinkets(), game.deathcounts);
        for (size_t k = 0; k < obj.entities.size(); ++k) {
            const entclass& e = obj.entities[k];
            if ((int)k != pi && (e.harmful || e.isplatform))
                printf(" %d,%d,%d,%d,%d,%d", e.xp, e.yp, e.w, e.h, (int)e.vx, (int)e.vy);
        }
        puts(""); fflush(stdout);
        char buf[24];
        if (fgets(buf, sizeof(buf), stdin) == NULL) exit(0);
        const int keymask = atoi(buf);
        game.press_left = (keymask & 1) != 0;
        game.press_right = (keymask & 2) != 0;
        game.press_action = (keymask & 4) != 0;
    }
}
