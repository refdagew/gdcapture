#define NOMINMAX
#include <Geode/Geode.hpp>
#include <Geode/modify/CCEGLView.hpp>
#include <Geode/utils/web.hpp>
#include <Geode/utils/async.hpp>

#include <Windows.h>
#include <GL/gl.h>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <string>
#include <vector>

using namespace geode::prelude;

namespace {
    constexpr int TARGET_WIDTH = 640;
    constexpr int TARGET_HEIGHT = 360;
    constexpr auto CAPTURE_INTERVAL = std::chrono::duration<double>(1.0 / 60.0);

    std::chrono::steady_clock::time_point g_lastCapture{};
    std::atomic<bool> g_firstFrameSent = false;
    std::atomic<bool> g_frameErrorLogged = false;
    std::atomic<bool> g_uploadInFlight = false;

    void captureFrame() {
        const auto now = std::chrono::steady_clock::now();
        if (g_lastCapture.time_since_epoch().count() != 0 &&
            now - g_lastCapture < CAPTURE_INTERVAL) {
            return;
        }
        g_lastCapture = now;

        GLint viewport[4] = {0, 0, 0, 0};
        glGetIntegerv(GL_VIEWPORT, viewport);
        const int sourceWidth = viewport[2];
        const int sourceHeight = viewport[3];
        if (sourceWidth <= 0 || sourceHeight <= 0 ||
            sourceWidth > 8192 || sourceHeight > 8192) {
            return;
        }

        // Read the completed game frame while the game's GL context is current.
        std::vector<std::uint8_t> source(
            static_cast<std::size_t>(sourceWidth) * sourceHeight * 4
        );
        GLint previousPackAlignment = 4;
        glGetIntegerv(GL_PACK_ALIGNMENT, &previousPackAlignment);
        glPixelStorei(GL_PACK_ALIGNMENT, 1);
        glReadPixels(
            viewport[0], viewport[1], sourceWidth, sourceHeight,
            GL_RGBA, GL_UNSIGNED_BYTE, source.data()
        );
        glPixelStorei(GL_PACK_ALIGNMENT, previousPackAlignment);
        if (glGetError() != GL_NO_ERROR) {
            if (!g_frameErrorLogged.exchange(true)) {
                log::warn("GDCapture could not read the OpenGL framebuffer.");
            }
            return;
        }

        const int outputWidth = std::min(sourceWidth, TARGET_WIDTH);
        const int outputHeight = std::min(sourceHeight, TARGET_HEIGHT);
        std::vector<std::uint8_t> output(
            static_cast<std::size_t>(outputWidth) * outputHeight * 4
        );

        // Nearest-neighbour downscale. OpenGL rows are bottom-up; the viewer flips them.
        for (int y = 0; y < outputHeight; ++y) {
            const int sourceY = (y * sourceHeight) / outputHeight;
            for (int x = 0; x < outputWidth; ++x) {
                const int sourceX = (x * sourceWidth) / outputWidth;
                const auto sourceOffset =
                    (static_cast<std::size_t>(sourceY) * sourceWidth + sourceX) * 4;
                const auto outputOffset =
                    (static_cast<std::size_t>(y) * outputWidth + x) * 4;
                std::copy_n(source.data() + sourceOffset, 4, output.data() + outputOffset);
            }
        }

        if (g_uploadInFlight.exchange(true)) {
            return;
        }

        auto request = web::WebRequest();
        request.header("Content-Type", "application/octet-stream");
        request.header("X-Frame-Width", std::to_string(outputWidth));
        request.header("X-Frame-Height", std::to_string(outputHeight));
        request.timeout(std::chrono::seconds(2));
        request.bodyString(std::string(
            reinterpret_cast<const char*>(output.data()), output.size()
        ));

        async::spawn(
            request.post("http://127.0.0.1:8766/frame"),
            [](web::WebResponse response) {
                g_uploadInFlight.store(false);
                if (response.ok()) {
                    if (!g_firstFrameSent.exchange(true)) {
                        log::info("GDCapture sent its first game frame to the local server.");
                    }
                } else if (!g_frameErrorLogged.exchange(true)) {
                    log::warn("GDCapture frame upload failed (HTTP {}).", response.code());
                }
            }
        );
    }
}

class $modify(GDCaptureEGLView, cocos2d::CCEGLView) {
    void swapBuffers() {
        // Capture the completed back buffer before the game presents it.
        captureFrame();
        CCEGLView::swapBuffers();
    }
};

$on_mod(Loaded) {
    log::info("GDCapture loaded; starting local server handshake.");

    auto request = web::WebRequest();
    request.header("Content-Type", "application/json");
    request.bodyString(R"({"type":"geode-loaded","message":"Hello from Geometry Dash"})");
    request.timeout(std::chrono::seconds(4));

    async::spawn(
        request.post("http://127.0.0.1:8766/geode-loaded"),
        [](web::WebResponse response) {
            if (response.ok()) {
                log::info("GDCapture local server handshake succeeded (HTTP {}).", response.code());
            } else {
                log::warn("GDCapture local server handshake failed (HTTP {}). Is the Mac server running?", response.code());
            }
        }
    );
}
