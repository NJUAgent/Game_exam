// Run a real WebGL2 draw before selecting one renderer for this batch. Keep
// launch flags aligned with the pinned ServerEnvironment.open GPU path.
import {chromium} from 'playwright';
import {isHardwareGPU} from '/opt/gtagym/scripts/server-eval/protocol.mjs';

const browser = await chromium.launch({headless: true, args: [
    '--no-sandbox', '--no-proxy-server', '--use-gl=angle', '--use-angle=gl-egl',
    '--disable-accelerated-2d-canvas', '--disable-gpu-compositing', '--ignore-gpu-blocklist',
    '--disable-dev-shm-usage', '--disable-background-timer-throttling',
    '--disable-renderer-backgrounding', '--mute-audio',
]});
try {
    const page = await browser.newPage();
    const info = await page.evaluate(() => {
        const canvas = document.createElement('canvas');
        canvas.width = 1280;
        canvas.height = 720;
        const gl = canvas.getContext('webgl2');
        const ext = gl?.getExtension('WEBGL_debug_renderer_info');
        if (!ext) return null;
        gl.clearColor(0, 1, 0, 1);
        gl.clear(gl.COLOR_BUFFER_BIT);
        const pixel = new Uint8Array(4);
        gl.readPixels(640, 360, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
        if (gl.getError() !== gl.NO_ERROR || pixel.join() !== '0,255,0,255') return null;
        return {renderer: gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)};
    });
    if (!isHardwareGPU(info) || !/nvidia/i.test(info.renderer)) {
        console.error('No verified server hardware WebGL: ' + JSON.stringify(info));
        process.exitCode = 1;
    } else {
        console.log(JSON.stringify({renderer: 'gpu', renderer_name: info.renderer}));
    }
} finally {
    await browser.close();
}
