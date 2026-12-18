// WPUI native shell — SDL2 renderer for the reversed Windows Phone start screen.
// Data: scene.json (exported by scene_export.py from LayoutModification.xml + theme.json + tiles/)
// Build: cc main.c -o wpui $(sdl2-config --cflags --libs) -lpng
#include <SDL2/SDL.h>
#include <png.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAXITEMS 256

typedef struct {
    int x, y, w, h;
    char color[16];
    char label[64];
    char glyph[8];
    char img[256];
} Item;

static int W = 1080, H = 1920;
static char BG[16] = "#000000";
static Item items[MAXITEMS];
static int nitems = 0;

/* ---------- tiny JSON helpers (only for our own scene.json) ---------- */
static const char *find_key(const char *p, const char *key) {
    char pat[64]; snprintf(pat, sizeof pat, "\"%s\"", key);
    return strstr(p, pat);
}
static int jint(const char *p, const char *key, int dflt) {
    const char *q = find_key(p, key); if (!q) return dflt;
    q = strchr(q, ':'); if (!q) return dflt;
    return atoi(q + 1);
}
static void jstr(const char *p, const char *key, char *out, size_t n) {
    out[0] = 0;
    const char *q = find_key(p, key); if (!q) return;
    q = strchr(q, ':'); if (!q) return;
    q = strchr(q, '"'); if (!q) return;
    q++;
    size_t i = 0;
    while (*q && *q != '"' && i + 1 < n) {
        if (*q == '\\' && q[1]) { /* \uXXXX -> keep raw ascii marker */
            if (q[1] == 'u') { q += 6; continue; }
            q++; out[i++] = *q++; continue;
        }
        out[i++] = *q++;
    }
    out[i] = 0;
}
static void load_scene(const char *path) {
    FILE *f = fopen(path, "rb"); if (!f) { fprintf(stderr, "no %s\n", path); exit(1); }
    fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
    char *buf = malloc(n + 1); fread(buf, 1, n, f); buf[n] = 0; fclose(f);
    W = jint(buf, "w", 1080); H = jint(buf, "h", 1920);
    jstr(buf, "bg", BG, sizeof BG);
    const char *arr = strstr(buf, "\"items\"");
    const char *p = arr ? strchr(arr, '[') : NULL;
    while (p && (p = strchr(p, '{')) != NULL && nitems < MAXITEMS) {
        Item *it = &items[nitems];
        memset(it, 0, sizeof *it);
        it->x = jint(p, "x", 0); it->y = jint(p, "y", 0);
        it->w = jint(p, "w", 0); it->h = jint(p, "h", 0);
        jstr(p, "color", it->color, sizeof it->color);
        jstr(p, "label", it->label, sizeof it->label);
        jstr(p, "img", it->img, sizeof it->img);
        nitems++;
        p = strchr(p, '}'); if (p) p++;
    }
    free(buf);
}

static void hexcolor(const char *s, Uint8 *r, Uint8 *g, Uint8 *b) {
    unsigned v = 0;
    if (s[0] == '#') sscanf(s + 1, "%6x", &v);
    *r = (v >> 16) & 255; *g = (v >> 8) & 255; *b = v & 255;
}

/* ---------- PNG via libpng ---------- */
static SDL_Surface *load_png(const char *path) {
    FILE *fp = fopen(path, "rb"); if (!fp) return NULL;
    png_structp png = png_create_read_struct(PNG_LIBPNG_VER_STRING, 0, 0, 0);
    if (!png) { fclose(fp); return NULL; }
    png_infop info = png_create_info_struct(png);
    if (setjmp(png_jmpbuf(png))) { png_destroy_read_struct(&png, &info, 0); fclose(fp); return NULL; }
    png_init_io(png, fp); png_read_info(png, info);
    int w = png_get_image_width(png, info), h = png_get_image_height(png, info);
    png_set_expand(png); png_set_strip_16(png); png_set_gray_to_rgb(png);
    png_set_add_alpha(png, 0xff, PNG_FILLER_AFTER);
    png_read_update_info(png, info);
    SDL_Surface *s = SDL_CreateRGBSurfaceWithFormat(0, w, h, 32, SDL_PIXELFORMAT_RGBA32);
    png_bytep *rows = malloc(sizeof(png_bytep) * h);
    for (int i = 0; i < h; i++) rows[i] = (png_bytep)s->pixels + i * s->pitch;
    png_read_image(png, rows); free(rows);
    png_destroy_read_struct(&png, &info, 0); fclose(fp);
    return s;
}

int main(int argc, char **argv) {
    const char *scene = argc > 1 ? argv[1] : "scene.json";
    const char *shot  = argc > 2 ? argv[2] : NULL;
    load_scene(scene);
    if (SDL_Init(SDL_INIT_VIDEO) != 0) { fprintf(stderr, "SDL: %s\n", SDL_GetError()); return 1; }
    SDL_Window *win = SDL_CreateWindow("WPUI", SDL_WINDOWPOS_UNDEFINED, SDL_WINDOWPOS_UNDEFINED,
                                       W, H, SDL_WINDOW_HIDDEN);
    SDL_Renderer *ren = SDL_CreateRenderer(win, -1, SDL_RENDERER_SOFTWARE);
    SDL_RenderSetLogicalSize(ren, W, H);
    Uint8 br, bg_, bb; hexcolor(BG, &br, &bg_, &bb);
    SDL_SetRenderDrawColor(ren, br, bg_, bb, 255); SDL_RenderClear(ren);
    for (int i = 0; i < nitems; i++) {
        Item *it = &items[i];
        Uint8 r, g, b; hexcolor(it->color, &r, &g, &b);
        SDL_Rect rc = { it->x, it->y, it->w, it->h };
        SDL_SetRenderDrawColor(ren, r, g, b, 255); SDL_RenderFillRect(ren, &rc);
        if (it->img[0]) {
            char path[512]; snprintf(path, sizeof path, "%s", it->img);
            SDL_Surface *s = load_png(path);
            if (s) {
                SDL_Texture *t = SDL_CreateTextureFromSurface(ren, s);
                int tw, th; SDL_QueryTexture(t, 0, 0, &tw, &th);
                int side = it->w < it->h ? it->w : it->h;
                int dw = tw, dh = th;
                if (dw > side * 6 / 10) { dh = dh * (side * 6 / 10) / dw; dw = side * 6 / 10; }
                SDL_Rect dst = { it->x + (it->w - dw) / 2, it->y + (it->h - dh) / 2, dw, dh };
                SDL_RenderCopy(ren, t, NULL, &dst);
                SDL_DestroyTexture(t); SDL_FreeSurface(s);
            }
        }
    }
    SDL_RenderPresent(ren);
    if (shot) {
        SDL_Surface *out = SDL_CreateRGBSurfaceWithFormat(0, W, H, 32, SDL_PIXELFORMAT_ARGB8888);
        SDL_RenderReadPixels(ren, NULL, SDL_PIXELFORMAT_ARGB8888, out->pixels, out->pitch);
        SDL_SaveBMP(out, shot);
        SDL_FreeSurface(out);
        printf("saved %s (%dx%d, %d tiles)\n", shot, W, H, nitems);
    } else {
        SDL_Event e; int run = 1;
        while (run) { while (SDL_PollEvent(&e)) if (e.type == SDL_QUIT) run = 0; SDL_Delay(16); }
    }
    return 0;
}
