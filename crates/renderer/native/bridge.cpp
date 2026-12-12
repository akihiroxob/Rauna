#include "viewer/a3d_viewer.h"

#include <cstdint>
#include <cstddef>
#include <cstdio>
#include <new>

#ifdef ESP_PLATFORM
#include "esp_heap_caps.h"
#endif

namespace {

constexpr int WIDTH = 466;
constexpr int HEIGHT = 466;
constexpr int TILE_ROWS = 16;

using TileCallback = void (*)(
    void* user,
    const uint16_t* pixels,
    int y,
    int rows
);

struct Renderer {
    a3d::Viewer viewer;

    TileCallback callback = nullptr;
    void* callback_user = nullptr;
    bool failed = false;
};

#ifdef ESP_PLATFORM

void* alloc_internal(size_t size) {
    return heap_caps_malloc(
        size,
        MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT
    );
}

void* alloc_psram(size_t size) {
    return heap_caps_malloc(
        size,
        MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT
    );
}

void release_memory(void* ptr) {
    heap_caps_free(ptr);
}

#endif

void send_tile(
    void* user,
    const uint16_t* pixels,
    int x,
    int y,
    int w,
    int h
) {
    auto* renderer = static_cast<Renderer*>(user);

    if (!renderer->callback) {
        return;
    }

    if (!pixels || x != 0 || w != WIDTH ||
        y < 0 || h <= 0 || h > TILE_ROWS ||
        y > HEIGHT - h) {
        renderer->failed = true;
        return;
    }

    renderer->callback(
        renderer->callback_user,
        pixels,
        y,
        h
    );
}

} // namespace

extern "C" {

void* renderer_create(
    const uint8_t* model,
    size_t model_size
) {
    auto* renderer = new (std::nothrow) Renderer();

    if (!renderer) {
        return nullptr;
    }

#ifdef ESP_PLATFORM

    renderer->viewer.setAllocator(
        alloc_internal,
        release_memory
    );

    renderer->viewer.setLargeAllocator(
        alloc_psram,
        release_memory
    );

#endif

    a3d::Display display{};

    display.width = WIDTH;
    display.height = HEIGHT;
    display.user = renderer;
    display.sendTile = send_tile;
    display.swapBytes = false;

    a3d::ViewerConfig config{};
    config.tileHeight = TILE_ROWS;

    if (!renderer->viewer.begin(display, config)) {
        std::fprintf(stderr, "a3d: begin failed\n");
        delete renderer;
        return nullptr;
    }

    if (!renderer->viewer.openAsset(
        model,
        model_size
    )) {
        const char* error = renderer->viewer.error();

        std::fprintf(
            stderr,
            "a3d: %s\n",
            error ? error : "openAsset failed"
        );

        delete renderer;
        return nullptr;
    }

    if (renderer->viewer.clipCount() > 0) {
        renderer->viewer.selectClip(0);
        renderer->viewer.setPlaying(true);
    }

    return renderer;
}

int renderer_render(
    void* handle,
    float dt_ms,
    TileCallback callback,
    void* user
) {
    auto* renderer = static_cast<Renderer*>(handle);

    renderer->callback = callback;
    renderer->callback_user = user;
    renderer->failed = false;

    renderer->viewer.frame(dt_ms);

    renderer->callback = nullptr;
    renderer->callback_user = nullptr;

    return renderer->failed ? 0 : 1;
}

int renderer_select_clip(
    void* handle,
    uint32_t index
) {
    auto* renderer = static_cast<Renderer*>(handle);

    return renderer->viewer.selectClip(index) ? 1 : 0;
}

void renderer_orbit(
    void* handle,
    float yaw,
    float pitch
) {
    auto* renderer = static_cast<Renderer*>(handle);

    renderer->viewer.orbit(yaw, pitch);
}

void renderer_frame_model(void* handle, float margin) {
    auto* renderer = static_cast<Renderer*>(handle);
    renderer->viewer.frameModel(margin);
}

void renderer_destroy(void* handle) {
    delete static_cast<Renderer*>(handle);
}

} // extern "C"
