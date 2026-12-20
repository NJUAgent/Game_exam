/*
 * Game Exam headless Neverball driver. SPDX-License-Identifier: GPL-3.0-only
 * The server is included so the observer can read its private state in-place.
 */
#include "game_server.c"
#include "mapclib.h"
#include "base_image.h"

int hmd_stat(void) { return 0; }

/* Consume the native server's audiovisual notifications without a GUI. */
void game_proxy_enq(const union cmd *event)
{
    if (event->type == CMD_MAP) free(event->map.name);
    if (event->type == CMD_SOUND) free(event->sound.n);
}

/* mapclib and the SOL reader use only local files in the frozen package. */
fs_file fs_open_read(const char *p) { return (fs_file) fopen(p, "rb"); }
fs_file fs_open_write(const char *p) { return (fs_file) fopen(p, "wb"); }
int fs_close(fs_file f) { return fclose((FILE *) f); }
int fs_getc(fs_file f) { return fgetc((FILE *) f); }
int fs_putc(int c, fs_file f) { return fputc(c, (FILE *) f); }
char *fs_gets(char *s, int n, fs_file f) { return fgets(s, n, (FILE *) f); }
int fs_puts(const char *s, fs_file f) { return fputs(s, (FILE *) f); }
int fs_read(void *s, int n, fs_file f) { return (int) fread(s, 1, n, (FILE *) f); }
int fs_write(const void *s, int n, fs_file f) { return (int) fwrite(s, 1, n, (FILE *) f); }
int fs_add_path(const char *p) { return 1; }
int fs_set_write_dir(const char *p) { return 1; }
int fs_add_path_with_archives(const char *p) { return 1; }
void fs_set_logging(int enabled) {}

void *image_load(const char *name, int *w, int *h, int *channels)
{
    static const struct { const char *name; int w, h; } sizes[] = {
#include "sizes.h"
    };
    for (int i = 0; i < ARRAYSIZE(sizes); ++i)
        if (!strcmp(sizes[i].name, name))
        {
            *w = sizes[i].w;
            *h = sizes[i].h;
            return malloc(1);
        }
    return NULL;
}

static int compile_level(const char *src, const char *dst)
{
    mapc_context ctx;
    if (!mapc_init(&ctx)) return 1;
    mapc_set_src(ctx, src);
    mapc_set_dst(ctx, dst);
    int ok = mapc_compile(ctx);
    mapc_quit(&ctx);
    return !ok;
}

static int metadata(struct s_base *s, const char *key)
{
    for (int i = 0; i < s->dc; ++i)
        if (!strcmp(s->av + s->dv[i].ai, key))
            return atoi(s->av + s->dv[i].aj);
    return -1;
}

static void vector(const float *point)
{
    printf("[%.9g,%.9g,%.9g]", point[0], point[1], point[2]);
}

static void layout(int required)
{
    const struct s_base *s = vary.base;
    int comma = 0;
    printf("{\"required\":%d,\"limit\":%.9g,\"bottom\":%.9g,\"goals\":[", required, time_limit, s->vv[0].p[1]);
    for (int i = 0; i < s->zc; ++i)
    {
        if (i) putchar(',');
        printf("[");
        vector(s->zv[i].p);
        printf(",%.9g]", s->zv[i].r);
    }
    printf("],\"blocks\":[");
    for (int i = 0; i < s->lc; ++i)
    {
        struct b_lump *l = s->lv + i;
        if ((l->fl & L_DETAIL) || !l->vc) continue;
        if (comma++) putchar(',');
        putchar('[');
        for (int j = 0; j < l->vc; ++j)
        {
            if (j) putchar(',');
            vector(s->vv[s->iv[l->v0 + j]].p);
        }
        putchar(']');
    }
    puts("]}");
}

static void report(int ticks)
{
    struct v_ball *ball = vary.uv;
    int comma = 0;
    printf("{\"ticks\":%d,\"status\":%d,\"coins\":%d,\"open\":%d,", ticks, status, coins, goal_e);
    printf("\"elapsed\":%.9g,\"radius\":%.9g,\"tilt\":[%.9g,%.9g],", time_elapsed, ball->r, tilt.rz, -tilt.rx);
    printf("\"position\":"); vector(ball->p);
    printf(",\"velocity\":"); vector(ball->v);
    printf(",\"rotation\":"); vector(ball->w);
    printf(",\"items\":[");
    for (int i = 0; i < vary.hc; ++i)
    {
        const struct v_item *item = vary.hv + i;
        if (item->t == ITEM_NONE) continue;
        if (item->t != ITEM_COIN || item->mi >= 0) exit(3);
        if (comma++) putchar(',');
        printf("[");
        vector(item->p);
        printf(",%d]", item->n);
    }
    puts("]}");
    fflush(stdout);
}

int main(int argc, char **argv)
{
    if (argc == 3) return compile_level(argv[1], argv[2]);
    struct s_base manifest = {0};
    if (argc != 2 || !sol_load_meta(&manifest, argv[1])) return 1;
    int required = metadata(&manifest, "goal");
    int duration = metadata(&manifest, "time");
    sol_free_base(&manifest);
    if (required < 0 || duration < 1 || !game_server_init(argv[1], duration, required == 0))
        return 1;
    if (vary.pc || vary.xc || vary.jc || vary.uc != 1 || !vary.zc) return 2;

    game_set_cam(CAM_3);
    layout(required);
    report(0);
    int ticks = 0, x, z;
    while (status == GAME_NONE && scanf("%d %d", &x, &z) == 2)
    {
        game_set_z(x / 4.0f);
        game_set_x(z / 4.0f);
        for (int i = 0; i < UPS / 6 && status == GAME_NONE; ++i)
        {
            game_server_step(DT);
            ++ticks;
            /* The single-level progress_step hook from ball/progress.c. */
            if (!goal_e && coins >= required) game_set_goal();
        }
        report(ticks);
    }
    game_server_free(NULL);
    return 0;
}
