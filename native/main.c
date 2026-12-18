// WPUI native shell — SDL2 renderer for the reversed Windows Phone start screen.
// Data: scene.json (exported by scene_export.py from LayoutModification.xml + theme.json + tiles/)
// Build: cc main.c -o wpui $(sdl2-config --cflags --libs) -lpng
#include <SDL2/SDL.h>
#include <png.h>
#include <ft2build.h>
#include FT_FREETYPE_H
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
    char text_anchor[8];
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
        jstr(p, "text_anchor", it->text_anchor, sizeof it->text_anchor);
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


/* ---------- text via freetype ---------- */
static FT_Library g_ft;
static FT_Face g_face;      /* UI text (segoeui / msyh) */
static FT_Face g_icons;     /* Segoe MDL2 Assets (glyphs) */

static int ft_init(const char *text_font, const char *icon_font) {
    if (FT_Init_FreeType(&g_ft)) return 0;
    if (FT_New_Face(g_ft, text_font, 0, &g_face)) { fprintf(stderr, "font? %s\n", text_font); return 0; }
    if (icon_font) FT_New_Face(g_ft, icon_font, 0, &g_icons);
    return 1;
}

static unsigned utf8_next(const char **ps) {
    const unsigned char *s = (const unsigned char *)*ps;
    unsigned c = *s++;
    if (c >= 0xF0) { c = ((c & 7) << 18) | ((s[0] & 63) << 12) | ((s[1] & 63) << 6) | (s[2] & 63); s += 3; }
    else if (c >= 0xE0) { c = ((c & 15) << 12) | ((s[0] & 63) << 6) | (s[1] & 63); s += 2; }
    else if (c >= 0xC0) { c = ((c & 31) << 6) | (s[0] & 63); s += 1; }
    *ps = (const char *)s;
    return c;
}

/* draw a UTF-8 string with freetype; returns advance width */
static int draw_text_max(SDL_Renderer *ren, FT_Face face, const char *txt, int x, int y, int px,
                     Uint8 r, Uint8 g, Uint8 b, int maxw) {
    if (!face) return 0;
    FT_Set_Pixel_Sizes(face, 0, px);
    int pen = x;
    while (*txt) {
        unsigned cp = utf8_next(&txt);
        if (cp == '\n') continue;
        if (FT_Load_Char(face, cp, FT_LOAD_RENDER)) continue;
        FT_GlyphSlot gl = face->glyph;
        int bw = gl->bitmap.width, bh = gl->bitmap.rows;
        if (bw && bh) {
            SDL_Surface *s = SDL_CreateRGBSurfaceWithFormat(0, bw, bh, 32, SDL_PIXELFORMAT_ARGB8888);
            SDL_LockSurface(s);
            for (int yy = 0; yy < bh; yy++) {
                unsigned char *src = gl->bitmap.buffer + yy * gl->bitmap.pitch;
                Uint32 *dst = (Uint32 *)((unsigned char *)s->pixels + yy * s->pitch);
                for (int xx = 0; xx < bw; xx++) {
                    Uint8 a = src[xx];
                    dst[xx] = ((Uint32)a << 24) | ((Uint32)r << 16) | ((Uint32)g << 8) | b;
                }
            }
            SDL_UnlockSurface(s);
            SDL_Texture *t = SDL_CreateTextureFromSurface(ren, s);
            SDL_Rect dst = { pen + gl->bitmap_left, y - gl->bitmap_top, bw, bh };
            SDL_RenderCopy(ren, t, NULL, &dst);
            SDL_DestroyTexture(t);
            SDL_FreeSurface(s);
        }
        pen += gl->advance.x >> 6;
        if (maxw > 0 && pen - x > maxw) break;
    }
    return pen - x;
}

static int draw_text(SDL_Renderer *ren, FT_Face face, const char *txt, int x, int y, int px,
                     Uint8 r, Uint8 g, Uint8 b) {
    return draw_text_max(ren, face, txt, x, y, px, r, g, b, 0);
}

static int draw_text_measure(FT_Face face, const char *txt, int px, int maxw) {
    if (!face) return 0;
    FT_Set_Pixel_Sizes(face, 0, px);
    int w = 0;
    while (*txt) {
        unsigned cp = utf8_next(&txt);
        if (FT_Load_Char(face, cp, FT_LOAD_DEFAULT)) continue;
        w += face->glyph->advance.x >> 6;
        if (maxw > 0 && w > maxw) break;
    }
    return w;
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

static int app_open = -1;

static void draw_start(SDL_Renderer *ren) {
    Uint8 br, bg_, bb; hexcolor(BG, &br, &bg_, &bb);
    SDL_SetRenderDrawColor(ren, br, bg_, bb, 255); SDL_RenderClear(ren);
    for (int i = 0; i < nitems; i++) {
        Item *it = &items[i];
        Uint8 r, g, b; hexcolor(it->color, &r, &g, &b);
        SDL_Rect rc = { it->x, it->y, it->w, it->h };
        SDL_SetRenderDrawColor(ren, r, g, b, 255); SDL_RenderFillRect(ren, &rc);
        if (it->img[0]) {
            SDL_Surface *s = load_png(it->img);
            if (s) {
                SDL_Texture *t = SDL_CreateTextureFromSurface(ren, s);
                int tw, th; SDL_QueryTexture(t, 0, 0, &tw, &th);
                int side = it->w < it->h ? it->w : it->h;
                int dw = tw, dh = th;
                if (dw > side) { dh = dh * side / dw; dw = side; }
                SDL_Rect dst = { it->x + (it->w - dw) / 2, it->y + (it->h - dh) / 2, dw, dh };
                SDL_RenderCopy(ren, t, NULL, &dst);
                SDL_DestroyTexture(t); SDL_FreeSurface(s);
            }
        }
    }
    for (int i = 0; i < nitems; i++) {
        Item *it = &items[i];
        if (!it->label[0]) continue;
        int fs = it->w < 200 ? 16 : 22;
        int ty = (it->text_anchor[1] == 't') ? it->y + 6 : it->y + it->h - 6 - fs;
        if (it->text_anchor[0] == 'r') {
            int tw = draw_text_measure(g_face, it->label, fs, it->w - 16);
            draw_text_max(ren, g_face, it->label, it->x + it->w - 8 - tw, ty, fs, 255, 255, 255, it->w - 16);
        } else {
            draw_text_max(ren, g_face, it->label, it->x + 8, ty, fs, 255, 255, 255, it->w - 16);
        }
    }
    draw_text(ren, g_face, "14:26", 24, 58, 28, 255, 255, 255);
    /* status bar: signal bars + battery (top-right) */
    for (int i = 0; i < 4; i++) {
        int bh = 8 + i * 5;
        SDL_Rect b = { W - 150 + i * 12, 62 - bh, 8, bh };
        SDL_SetRenderDrawColor(ren, 255, 255, 255, 255);
        SDL_RenderFillRect(ren, &b);
    }
    {
        SDL_Rect bo = { W - 90, 40, 44, 22 };
        SDL_SetRenderDrawColor(ren, 255, 255, 255, 255);
        SDL_RenderDrawRect(ren, &bo);
        SDL_Rect bf = { bo.x + 3, bo.y + 3, 30, 16 };
        SDL_RenderFillRect(ren, &bf);
        SDL_Rect bn = { bo.x + bo.w, bo.y + 6, 4, 10 };
        SDL_RenderFillRect(ren, &bn);
    }
}

static void draw_app(SDL_Renderer *ren) {
    SDL_SetRenderDrawColor(ren, 0, 0, 0, 255); SDL_RenderClear(ren);
    Item *it = &items[app_open];
    draw_text(ren, g_face, "<", 24, 84, 44, 255, 255, 255);
    draw_text(ren, g_face, it->label, 110, 84, 44, 255, 255, 255);
    if (it->img[0]) {
        SDL_Surface *s = load_png(it->img);
        if (s) {
            SDL_Texture *t = SDL_CreateTextureFromSurface(ren, s);
            int tw, th; SDL_QueryTexture(t, 0, 0, &tw, &th);
            int dw = 320, dh = th * 320 / tw;
            SDL_Rect dst = { (W - dw) / 2, 420, dw, dh };
            SDL_RenderCopy(ren, t, NULL, &dst);
            SDL_DestroyTexture(t); SDL_FreeSurface(s);
        }
    }
    draw_text(ren, g_face, "app page (UIX tree)", 60, 860, 30, 160, 160, 160);
    draw_text(ren, g_face, "tap < to go back", 60, 910, 26, 120, 120, 120);
}

static void redraw(SDL_Renderer *ren) {
    if (app_open < 0) draw_start(ren); else draw_app(ren);
    SDL_RenderPresent(ren);
}

static void click_at(int x, int y) {
    if (app_open < 0) {
        for (int i = 0; i < nitems; i++)
            if (x >= items[i].x && x < items[i].x + items[i].w && y >= items[i].y && y < items[i].y + items[i].h) {
                app_open = i; return;
            }
    } else if (y < 160) {
        app_open = -1;
    }
}

int main(int argc, char **argv) {
    const char *scene = argc > 1 ? argv[1] : "scene.json";
    const char *shot  = argc > 2 ? argv[2] : NULL;
    load_scene(scene);
    ft_init(argc > 3 ? argv[3] : "../fonts/msyh.ttc",
            argc > 4 ? argv[4] : "../fonts/segmdl2.ttf");
    if (SDL_Init(SDL_INIT_VIDEO) != 0) { fprintf(stderr, "SDL: %s\n", SDL_GetError()); return 1; }
    SDL_Window *win = SDL_CreateWindow("WPUI", SDL_WINDOWPOS_UNDEFINED, SDL_WINDOWPOS_UNDEFINED,
                                       W, H, SDL_WINDOW_HIDDEN);
    SDL_Renderer *ren = SDL_CreateRenderer(win, -1, SDL_RENDERER_SOFTWARE);
    SDL_RenderSetLogicalSize(ren, W, H);
    /* optional simulated tap for headless shots:  wpui scene.json out.bmp font icon 340,200 */
    if (argc > 5) { int cx = 0, cy = 0; if (sscanf(argv[5], "%d,%d", &cx, &cy) == 2) click_at(cx, cy); }
    redraw(ren);
    if (shot) {
        SDL_Surface *out = SDL_CreateRGBSurfaceWithFormat(0, W, H, 32, SDL_PIXELFORMAT_ARGB8888);
        SDL_RenderReadPixels(ren, NULL, SDL_PIXELFORMAT_ARGB8888, out->pixels, out->pitch);
        SDL_SaveBMP(out, shot);
        SDL_FreeSurface(out);
        printf("saved %s (%dx%d, %d tiles, app=%d)\n", shot, W, H, nitems, app_open);
    } else {
        SDL_Event e; int run = 1;
        while (run) {
            while (SDL_PollEvent(&e)) {
                if (e.type == SDL_QUIT) run = 0;
                else if (e.type == SDL_MOUSEBUTTONDOWN) { click_at(e.button.x, e.button.y); redraw(ren); }
                else if (e.type == SDL_FINGERDOWN) { click_at(e.tfinger.x * W, e.tfinger.y * H); redraw(ren); }
            }
            SDL_Delay(16);
        }
    }
    return 0;
}
