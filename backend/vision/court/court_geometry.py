"""
Tennis court geometry constants.

Official ITF tennis court dimensions used for homography calibration
and rule engine boundary calculations.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class TennisCourtGeometry:
    """
    Official ITF tennis court dimensions in meters.

    Court coordinate system origin: top-left corner of the doubles court.
    X-axis: across the court (left to right).
    Y-axis: along the court (top baseline to bottom baseline).

    All measurements in meters per ITF regulations.
    """

    # Court widths
    DOUBLES_WIDTH: float = 10.97        # Full doubles court width
    SINGLES_WIDTH: float = 8.23         # Singles sideline to sideline
    DOUBLES_ALLEY: float = 1.37         # Width of each doubles alley

    # Court lengths
    FULL_LENGTH: float = 23.77          # Baseline to baseline
    HALF_LENGTH: float = 11.885         # Net to baseline
    SERVICE_LINE_DIST: float = 6.40     # Net to service line
    NO_MANS_LAND: float = 5.485         # Service line to baseline (11.885 - 6.40)

    # Net
    NET_HEIGHT_CENTER: float = 0.914    # Net height at center (3 feet)
    NET_HEIGHT_POSTS: float = 1.07      # Net height at posts (3.5 feet)

    # Ball
    BALL_DIAMETER: float = 0.067        # ~6.7 cm diameter
    BALL_RADIUS: float = 0.0335         # ~3.35 cm radius

    @property
    def service_box_width(self) -> float:
        """Width of a single service box."""
        return self.SINGLES_WIDTH / 2

    @property
    def service_box_depth(self) -> float:
        """Depth of a service box (net to service line)."""
        return self.SERVICE_LINE_DIST

    def get_court_corners_meters(self) -> list[tuple[float, float]]:
        """
        Get the 4 corners of the singles court in meters.

        Returns: [(x, y), ...] — top-left, top-right, bottom-right, bottom-left
        of the singles court.
        """
        alley = self.DOUBLES_ALLEY
        return [
            (alley, 0.0),                                              # Top-left singles
            (alley + self.SINGLES_WIDTH, 0.0),                         # Top-right singles
            (alley + self.SINGLES_WIDTH, self.FULL_LENGTH),             # Bottom-right singles
            (alley, self.FULL_LENGTH),                                  # Bottom-left singles
        ]

    def get_doubles_corners_meters(self) -> list[tuple[float, float]]:
        """Get the 4 corners of the doubles court in meters."""
        return [
            (0.0, 0.0),                                                # Top-left doubles
            (self.DOUBLES_WIDTH, 0.0),                                  # Top-right doubles
            (self.DOUBLES_WIDTH, self.FULL_LENGTH),                     # Bottom-right doubles
            (0.0, self.FULL_LENGTH),                                    # Bottom-left doubles
        ]

    def get_service_box_deuce_near(self) -> list[tuple[float, float]]:
        """
        Deuce service box on the near (bottom) side of the court.

        Returns: [(x, y), ...] — 4 corners of the box.
        """
        alley = self.DOUBLES_ALLEY
        center_x = alley + self.SINGLES_WIDTH / 2
        net_y = self.HALF_LENGTH
        service_y = net_y + self.SERVICE_LINE_DIST

        return [
            (center_x, net_y),
            (alley + self.SINGLES_WIDTH, net_y),
            (alley + self.SINGLES_WIDTH, service_y),
            (center_x, service_y),
        ]

    def get_service_box_ad_near(self) -> list[tuple[float, float]]:
        """Ad service box on the near (bottom) side."""
        alley = self.DOUBLES_ALLEY
        center_x = alley + self.SINGLES_WIDTH / 2
        net_y = self.HALF_LENGTH
        service_y = net_y + self.SERVICE_LINE_DIST

        return [
            (alley, net_y),
            (center_x, net_y),
            (center_x, service_y),
            (alley, service_y),
        ]

    def get_service_box_deuce_far(self) -> list[tuple[float, float]]:
        """Deuce service box on the far (top) side."""
        alley = self.DOUBLES_ALLEY
        center_x = alley + self.SINGLES_WIDTH / 2
        net_y = self.HALF_LENGTH
        service_y = net_y - self.SERVICE_LINE_DIST

        return [
            (alley, service_y),
            (center_x, service_y),
            (center_x, net_y),
            (alley, net_y),
        ]

    def get_service_box_ad_far(self) -> list[tuple[float, float]]:
        """Ad service box on the far (top) side."""
        alley = self.DOUBLES_ALLEY
        center_x = alley + self.SINGLES_WIDTH / 2
        net_y = self.HALF_LENGTH
        service_y = net_y - self.SERVICE_LINE_DIST

        return [
            (center_x, service_y),
            (alley + self.SINGLES_WIDTH, service_y),
            (alley + self.SINGLES_WIDTH, net_y),
            (center_x, net_y),
        ]


# Singleton instance with official ITF dimensions
COURT = TennisCourtGeometry()
