"""
Tennis court geometry for the rule engine.

This is a separate module from vision/court/court_geometry.py
because the rule engine must not import from the vision layer.
Uses the same ITF dimensions.
"""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class CourtZone:
    """A rectangular zone on the tennis court in meters."""
    name: str
    x_min: float
    y_min: float
    x_max: float
    y_max: float

    def contains(self, x: float, y: float) -> bool:
        """Check if a point is inside this zone."""
        return self.x_min <= x <= self.x_max and self.y_min <= y <= self.y_max

    def distance_to_boundary(self, x: float, y: float) -> float:
        """
        Signed distance from point to the nearest boundary of this zone.

        Negative = inside the zone
        Positive = outside the zone
        """
        dx = max(self.x_min - x, 0, x - self.x_max)
        dy = max(self.y_min - y, 0, y - self.y_max)

        if dx == 0 and dy == 0:
            # Inside: return negative of distance to nearest edge
            return -min(
                x - self.x_min,
                self.x_max - x,
                y - self.y_min,
                self.y_max - y,
            )
        else:
            return (dx ** 2 + dy ** 2) ** 0.5

    def distance_to_nearest_line(self, x: float, y: float) -> float:
        """
        Distance from point to the nearest line of this zone's boundary.

        Always positive. Used for on-line detection.
        """
        distances = [
            abs(x - self.x_min),
            abs(x - self.x_max),
            abs(y - self.y_min),
            abs(y - self.y_max),
        ]
        return min(distances)


# Official ITF dimensions in meters
DOUBLES_WIDTH = 10.97
SINGLES_WIDTH = 8.23
DOUBLES_ALLEY = 1.37
FULL_LENGTH = 23.77
HALF_LENGTH = 11.885
SERVICE_LINE_DIST = 6.40
BALL_RADIUS = 0.0335

# Court zones in meters (origin = top-left of doubles court)

# Full singles court
SINGLES_COURT = CourtZone(
    name="SINGLES_COURT",
    x_min=DOUBLES_ALLEY,
    y_min=0.0,
    x_max=DOUBLES_ALLEY + SINGLES_WIDTH,
    y_max=FULL_LENGTH,
)

# Full doubles court
DOUBLES_COURT = CourtZone(
    name="DOUBLES_COURT",
    x_min=0.0,
    y_min=0.0,
    x_max=DOUBLES_WIDTH,
    y_max=FULL_LENGTH,
)

# Service boxes (4 total)
SERVICE_BOX_DEUCE_FAR = CourtZone(
    name="SERVICE_BOX_DEUCE_FAR",
    x_min=DOUBLES_ALLEY,
    y_min=HALF_LENGTH - SERVICE_LINE_DIST,
    x_max=DOUBLES_ALLEY + SINGLES_WIDTH / 2,
    y_max=HALF_LENGTH,
)

SERVICE_BOX_AD_FAR = CourtZone(
    name="SERVICE_BOX_AD_FAR",
    x_min=DOUBLES_ALLEY + SINGLES_WIDTH / 2,
    y_min=HALF_LENGTH - SERVICE_LINE_DIST,
    x_max=DOUBLES_ALLEY + SINGLES_WIDTH,
    y_max=HALF_LENGTH,
)

SERVICE_BOX_DEUCE_NEAR = CourtZone(
    name="SERVICE_BOX_DEUCE_NEAR",
    x_min=DOUBLES_ALLEY + SINGLES_WIDTH / 2,
    y_min=HALF_LENGTH,
    x_max=DOUBLES_ALLEY + SINGLES_WIDTH,
    y_max=HALF_LENGTH + SERVICE_LINE_DIST,
)

SERVICE_BOX_AD_NEAR = CourtZone(
    name="SERVICE_BOX_AD_NEAR",
    x_min=DOUBLES_ALLEY,
    y_min=HALF_LENGTH,
    x_max=DOUBLES_ALLEY + SINGLES_WIDTH / 2,
    y_max=HALF_LENGTH + SERVICE_LINE_DIST,
)

# Near half court (Player 1 side)
NEAR_COURT = CourtZone(
    name="NEAR_COURT",
    x_min=DOUBLES_ALLEY,
    y_min=HALF_LENGTH,
    x_max=DOUBLES_ALLEY + SINGLES_WIDTH,
    y_max=FULL_LENGTH,
)

# Far half court (Player 2 side)
FAR_COURT = CourtZone(
    name="FAR_COURT",
    x_min=DOUBLES_ALLEY,
    y_min=0.0,
    x_max=DOUBLES_ALLEY + SINGLES_WIDTH,
    y_max=HALF_LENGTH,
)
