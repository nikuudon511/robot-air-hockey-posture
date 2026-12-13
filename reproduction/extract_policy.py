import hashlib, pathlib

if not (
    hashlib.sha256(pathlib.Path("balanced.ckpt").read_bytes()).hexdigest()
    == "9c96c252cddd57b61a615910e84bf3435a035eaa9e7a7ab9c2e2e09798a37201"
):
    raise ValueError("Unexpected checkpoint hash")
import numpy as np, pickle


class Read(pickle.Unpickler):
    def find_class(self, m, k):
        if (m, k) in [
            ("numpy.core.multiarray", "_reconstruct"),
            ("numpy", "ndarray"),
            ("numpy", "dtype"),
            ("numpy.core.multiarray", "scalar"),
        ]:
            return super().find_class(m, k)
        if m.startswith("optax.") and k.endswith("State"):
            return type(
                k, (tuple,), {"__new__": lambda cls, *args: tuple.__new__(cls, args)}
            )
        raise ValueError((m, k))


d = Read(open("balanced.ckpt", "rb")).load()
print(d.keys(), d["step"])
a = {
    k: v
    for k, v in d["agent"].items()
    if any(x in k for x in ("/actor/", "/rssm/", "/enc/")) and "opt" not in k
}
for k, v in a.items():
    print(k, v.shape)
np.savez("policy.npz", **a)
print(
    [(k, v.shape) for k, v in d["agent"].items() if "enc" in k and hasattr(v, "shape")][
        :18
    ]
)
