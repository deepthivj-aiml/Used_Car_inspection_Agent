from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List


def download_images(listings: List[Dict[str, Any]], output_dir: str = "data_pipeline/downloads") -> List[Dict[str, Any]]:
    """Create local placeholder files for listing images."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    for listing in listings:
        image_urls = listing.get("image_urls", [])
        if not image_urls:
            continue
        local_path = output_path / f"{listing.get('listing_id', 'listing')}.jpg"
        local_path.write_bytes(b"placeholder-image")
        listing["image_path"] = str(local_path)
    return listings
