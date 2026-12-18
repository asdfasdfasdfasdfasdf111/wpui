# WPUI native shell (SDL2 + libpng). On macOS: brew install sdl2 libpng
CFLAGS  ?= -O2
LDLIBS  ?= -lSDL2 -lpng -lz
INC     ?= $(shell pkg-config --cflags sdl2 2>/dev/null || echo -I/opt/homebrew/include)
LIB     ?= $(shell pkg-config --libs sdl2 2>/dev/null || echo -L/opt/homebrew/lib)

wpui: main.c
	cc $(CFLAGS) main.c -o wpui $(INC) $(LIB) $(LDLIBS)

scene.json: scene_export.py ../shell/LayoutModification.xml ../theme.json
	python3 scene_export.py

shot: wpui scene.json
	SDL_VIDEODRIVER=dummy ./wpui scene.json wpui_shot.bmp

clean:
	rm -f wpui wpui_shot.bmp
