import { getDocument, GlobalWorkerOptions } from "pdfjs-dist";
import pdfWorker from "pdfjs-dist/build/pdf.worker.min.mjs?worker&url";

GlobalWorkerOptions.workerSrc = pdfWorker;

export async function renderPdf(base64: string, pageNumber: number, canvas: HTMLCanvasElement) {
  const data = Uint8Array.from(atob(base64), character => character.charCodeAt(0));
  const task = getDocument({
    data, enableXfa: false, useSystemFonts: false,
    disableFontFace: true, isOffscreenCanvasSupported: false, maxImageSize: 4_000_000,
  });
  const timeout = setTimeout(() => void task.destroy(), 15_000);
  try {
    const pdf = await task.promise;
    const page = await pdf.getPage(pageNumber);
    const original = page.getViewport({ scale: 1 });
    const scale = Math.min(2, 1000 / Math.max(original.width, 1), 2500 / Math.max(original.height, 1));
    const viewport = page.getViewport({ scale });
    canvas.width = Math.ceil(viewport.width);
    canvas.height = Math.ceil(viewport.height);
    await page.render({ canvas, viewport, annotationMode: 0 }).promise;
    return pdf.numPages;
  } finally {
    clearTimeout(timeout);
    await task.destroy();
  }
}
