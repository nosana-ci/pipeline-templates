"""Ultralytics' live inference page, adapted to run behind the Nosana proxy."""
import io

from ultralytics.solutions.inference import MAX_UPLOAD, Handler, Inference


class BufferedHandler(Handler):
    """Read the whole upload before replying: the proxy drops the rest of it once a reply starts."""

    def do_POST(self):
        size = int(self.headers["Content-Length"] or 0)
        if 0 < size <= MAX_UPLOAD:
            self.rfile = io.BytesIO(self.rfile.read(size))
        super().do_POST()


app = Inference(host="0.0.0.0", port=8501)
app.server.RequestHandlerClass = BufferedHandler
app.inference()
