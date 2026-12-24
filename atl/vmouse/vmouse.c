// A virtual mouse that stays connected. Reads "x y" lines, clicks there; "x y x2 y2" drags. Screen size: argv[1] argv[2].
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>
#include "vp.h"
static struct wl_seat *seat;
static struct zwlr_virtual_pointer_manager_v1 *mgr;
static void add(void *d, struct wl_registry *r, uint32_t name, const char *iface, uint32_t v)
{
	if (!strcmp(iface, "wl_seat")) seat = wl_registry_bind(r, name, &wl_seat_interface, 1);
	if (!strcmp(iface, "zwlr_virtual_pointer_manager_v1")) mgr = wl_registry_bind(r, name, &zwlr_virtual_pointer_manager_v1_interface, 1);
}
static void gone(void *d, struct wl_registry *r, uint32_t name) {}
static const struct wl_registry_listener listener = {add, gone};
static uint32_t now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000 + t.tv_nsec / 1000000; }
int main(int argc, char **argv)
{
	int w = atoi(argv[1]), h = atoi(argv[2]), x, y;
	struct wl_display *dpy = wl_display_connect(NULL);
	if (!dpy) return 1;
	wl_registry_add_listener(wl_display_get_registry(dpy), &listener, NULL);
	wl_display_roundtrip(dpy);
	if (!mgr) return 2;
	struct zwlr_virtual_pointer_v1 *p = zwlr_virtual_pointer_manager_v1_create_virtual_pointer(mgr, seat);
	wl_display_roundtrip(dpy);
	char line[100];
	while (fgets(line, sizeof line, stdin)) {
		int x2, y2, n = sscanf(line, "%d %d %d %d", &x, &y, &x2, &y2);
		if (n < 2) continue;
		for (int i = 0; i < 2; i++) { // two moves, so that the window under the pointer has been entered
			zwlr_virtual_pointer_v1_motion_absolute(p, now(), x + i, y, w, h);
			zwlr_virtual_pointer_v1_frame(p); wl_display_roundtrip(dpy); usleep(80000);
		}
		for (int down = 1; down >= 0; down--) {
			zwlr_virtual_pointer_v1_button(p, now(), 0x110, down);
			zwlr_virtual_pointer_v1_frame(p); wl_display_roundtrip(dpy); usleep(80000);
			for (int i = 1; down && n == 4 && i <= 15; i++) {
				zwlr_virtual_pointer_v1_motion_absolute(p, now(), x + (x2 - x) * i / 15, y + (y2 - y) * i / 15, w, h);
				zwlr_virtual_pointer_v1_frame(p); wl_display_roundtrip(dpy); usleep(16000);
			}
		}
	}
	return 0;
}
