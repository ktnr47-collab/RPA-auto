from .x_twitter import XPoster
from .instagram import InstagramPoster
from .threads import ThreadsPoster
from .tiktok import TikTokPoster

PLATFORM_CLASSES = {
    "x": XPoster,
    "instagram": InstagramPoster,
    "threads": ThreadsPoster,
    "tiktok": TikTokPoster,
}
