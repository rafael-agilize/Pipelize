from baserow.ws.registries import PageType


class PipePageType(PageType):
    """
    WebSocket page type for a pipe. Users subscribe by providing a pipe_id.
    All phase and card updates for the pipe are broadcast to this page group.
    """

    type = "pipe"
    parameters = ["pipe_id"]

    def can_add(self, user, web_socket_id, pipe_id, **kwargs):
        """
        Allow access if the pipe exists and the user has access.
        For now, allow all authenticated users to subscribe.
        """

        if not pipe_id:
            return False

        try:
            from baserow.contrib.pipe.models import Pipe

            Pipe.objects.get(pk=pipe_id)
        except Exception:
            return False

        return True

    def get_group_name(self, pipe_id, **kwargs):
        return f"pipe-{pipe_id}"

    def get_permission_channel_group_name(self, pipe_id, **kwargs):
        return f"permissions-pipe-{pipe_id}"
