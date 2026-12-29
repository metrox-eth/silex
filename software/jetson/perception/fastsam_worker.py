"""Local TensorRT worker for the workshop's 848 x 480 stream after letterboxing."""

from pathlib import Path
import sys
from jetson_guard_worker import Runner
import numpy as np

runner = Runner(Path(sys.argv[1]))
try:
    inputs = (1, 3, 384, 640)
    shapes = {"output0": (1, 37, 5040), "output1": (1, 32, 96, 160)}
    source = np.empty(inputs, np.float32)
    outputs = {name: np.empty(shape, np.float32) for name, shape in shapes.items()}
    for name, array in {"images": source, **outputs}.items():
        if tuple(runner.ctx.get_tensor_shape(name)) != array.shape:
            raise ValueError(f"Unexpected TensorRT shape for {name}")
        runner.device(name, array.nbytes)
    print("READY", flush=True)
    while True:
        data = sys.stdin.buffer.read(source.nbytes)
        if not data:
            break
        if len(data) != source.nbytes:
            raise EOFError("incomplete frame")
        source = np.frombuffer(data, dtype=np.float32).reshape(inputs)
        n = source.nbytes
        runner.check(
            runner.cuda.cudaMemcpyAsync(
                runner.buf["images"][0], source.ctypes.data, n, 1, runner.stream
            )
        )
        if not runner.ctx.execute_async_v3(runner.stream.value):
            raise RuntimeError("TensorRT rejected frame")
        for name, out in outputs.items():
            runner.check(
                runner.cuda.cudaMemcpyAsync(
                    out.ctypes.data, runner.buf[name][0], out.nbytes, 2, runner.stream
                )
            )
        runner.check(runner.cuda.cudaStreamSynchronize(runner.stream))
        for out in outputs.values():
            sys.stdout.buffer.write(memoryview(out).cast("B"))
        sys.stdout.buffer.flush()
finally:
    runner.close()
