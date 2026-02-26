from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from baserow.api.decorators import map_exceptions
from baserow.core.handler import CoreHandler
from baserow.contrib.pipe.exceptions import (
    NoPhaseAvailableError,
    StartFormDisabledError,
    StartFormNotFoundError,
)
from baserow.contrib.pipe.handler import StartFormHandler
from baserow.contrib.pipe.operations import (
    ReadStartFormOperationType,
    SubmitStartFormOperationType,
    UpdateStartFormOperationType,
)
from baserow.contrib.pipe.throttling import StartFormAnonThrottle

from .errors import (
    ERROR_NO_PHASE_AVAILABLE,
    ERROR_START_FORM_DISABLED,
    ERROR_START_FORM_NOT_FOUND,
)
from .serializers import (
    StartFormSerializer,
    StartFormSubmitSerializer,
    StartFormUpdateSerializer,
)


class StartFormConfigView(APIView):
    """
    GET: retrieve start form config for a pipe.
    PATCH: update start form config (title, description, field_options, public).
    """

    @map_exceptions({StartFormNotFoundError: ERROR_START_FORM_NOT_FOUND})
    def get(self, request, pipe_id):
        form = StartFormHandler.get_start_form(pipe_id)
        CoreHandler().check_permissions(
            request.user,
            ReadStartFormOperationType.type,
            workspace=form.pipe.workspace,
            context=form.pipe,
        )
        serializer = StartFormSerializer(form)
        return Response(serializer.data)

    @map_exceptions({StartFormNotFoundError: ERROR_START_FORM_NOT_FOUND})
    def patch(self, request, pipe_id):
        form = StartFormHandler.get_start_form(pipe_id)
        CoreHandler().check_permissions(
            request.user,
            UpdateStartFormOperationType.type,
            workspace=form.pipe.workspace,
            context=form.pipe,
        )
        update_serializer = StartFormUpdateSerializer(data=request.data, partial=True)
        update_serializer.is_valid(raise_exception=True)
        form = StartFormHandler.update_start_form(
            request.user, form, **update_serializer.validated_data
        )
        serializer = StartFormSerializer(form)
        return Response(serializer.data)


class SubmitStartFormView(APIView):
    """
    POST: submit form data for a pipe to create a card in the first phase.
    Requires authentication (guest access is handled in plan 06-02).
    """

    @map_exceptions(
        {
            StartFormNotFoundError: ERROR_START_FORM_NOT_FOUND,
            NoPhaseAvailableError: ERROR_NO_PHASE_AVAILABLE,
        }
    )
    def post(self, request, pipe_id):
        form = StartFormHandler.get_start_form(pipe_id)
        CoreHandler().check_permissions(
            request.user,
            SubmitStartFormOperationType.type,
            workspace=form.pipe.workspace,
            context=form.pipe,
        )
        submit_serializer = StartFormSubmitSerializer(data=request.data)
        submit_serializer.is_valid(raise_exception=True)
        card = StartFormHandler.submit(
            request.user,
            form,
            submit_serializer.validated_data.get("data", {}),
        )
        return Response(
            {"card_id": card.pk, "card_number": card.card_number},
            status=status.HTTP_201_CREATED,
        )


class PublicStartFormMetaView(APIView):
    """
    GET: retrieve public form metadata by token.
    AllowAny — no authentication required.
    """

    permission_classes = (AllowAny,)
    authentication_classes = []  # Disable auth entirely for public endpoint

    @map_exceptions(
        {
            StartFormNotFoundError: ERROR_START_FORM_NOT_FOUND,
            StartFormDisabledError: ERROR_START_FORM_DISABLED,
        }
    )
    def get(self, request, token):
        form = StartFormHandler.get_public_form_by_token(token)
        serializer = StartFormSerializer(form)
        return Response(serializer.data)


class PublicSubmitStartFormView(APIView):
    """
    POST: submit form data as a guest (no authentication required).
    AllowAny + IP-based rate limiting via StartFormAnonThrottle.
    """

    permission_classes = (AllowAny,)
    authentication_classes = []
    throttle_classes = [StartFormAnonThrottle]

    @map_exceptions(
        {
            StartFormNotFoundError: ERROR_START_FORM_NOT_FOUND,
            StartFormDisabledError: ERROR_START_FORM_DISABLED,
            NoPhaseAvailableError: ERROR_NO_PHASE_AVAILABLE,
        }
    )
    def post(self, request, token):
        form = StartFormHandler.get_public_form_by_token(token)
        submit_serializer = StartFormSubmitSerializer(data=request.data)
        submit_serializer.is_valid(raise_exception=True)
        # user=None for guest submissions — CardHandler.create_card() handles this
        card = StartFormHandler.submit(
            None, form, submit_serializer.validated_data.get("data", {})
        )
        return Response(
            {"card_id": card.pk, "card_number": card.card_number},
            status=status.HTTP_201_CREATED,
        )
