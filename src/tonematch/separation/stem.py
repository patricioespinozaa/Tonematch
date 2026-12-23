"""What a separation model returns, and the error it raises."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


class SeparationError(Exception):
    """The song could not be separated. The message is shown to the user."""


@dataclass(frozen=True)
class Stem:
    """One isolated instrument."""

    samples: np.ndarray  # float32, shape (frames, channels)
    sample_rate: int
