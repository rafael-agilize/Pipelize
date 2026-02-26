from rest_framework.throttling import SimpleRateThrottle


class StartFormAnonThrottle(SimpleRateThrottle):
    """Rate limits anonymous Start Form submissions by IP address."""

    scope = "start_form_anon"

    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),  # REMOTE_ADDR or X-Forwarded-For
        }
