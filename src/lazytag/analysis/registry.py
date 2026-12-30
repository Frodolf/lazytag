from __future__ import annotations

from lazytag.analysis.protocol import ImageAnalyzer
from lazytag.analysis.strata import StrataImageAnalyzer
from lazytag.analysis.test_adapter import TestImageAnalyzer
from lazytag.config import Settings


def build_analyzer(settings: Settings) -> ImageAnalyzer:
    from lazytag.i18n import tr

    provider = settings.provider.lower()
    if provider == "test":
        return TestImageAnalyzer(tag_language=settings.tag_language)
    if provider == "strata":
        return StrataImageAnalyzer(
            base_url=settings.strata_base_url,
            model=settings.strata_model,
            timeout_s=settings.request_timeout_s,
            tag_language=settings.tag_language,
        )
    raise ValueError(tr("registry.unknown_provider", provider=settings.provider))