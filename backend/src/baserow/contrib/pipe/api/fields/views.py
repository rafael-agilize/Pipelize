from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from baserow.contrib.pipe.exceptions import PipeFieldNotFoundError
from baserow.contrib.pipe.handler import PipeFieldHandler
from baserow.contrib.pipe.models import Pipe
from baserow.contrib.pipe.operations import ListPhasesOperationType
from baserow.core.exceptions import UserNotInWorkspace
from baserow.core.handler import CoreHandler

from .serializers import (
    CreatePipeFieldSerializer,
    PipeFieldSerializer,
    UpdatePipeFieldSerializer,
)


class PipeFieldListView(APIView):
    """Lists fields for a pipe and creates new fields."""

    permission_classes = (IsAuthenticated,)

    def get(self, request, pipe_id: int):
        try:
            pipe = Pipe.objects.select_related("workspace").get(pk=pipe_id)
        except Pipe.DoesNotExist:
            return Response(
                {"error": "ERROR_PIPE_DOES_NOT_EXIST", "detail": "The pipe does not exist."},
                status=404,
            )

        try:
            CoreHandler().check_permissions(
                request.user,
                ListPhasesOperationType.type,
                workspace=pipe.workspace,
                context=pipe,
            )
        except UserNotInWorkspace:
            return Response(
                {"error": "ERROR_USER_NOT_IN_GROUP", "detail": "The user does not belong to this workspace."},
                status=400,
            )

        fields = PipeFieldHandler.list_fields(pipe)
        serializer = PipeFieldSerializer(fields, many=True)
        return Response(serializer.data)

    def post(self, request, pipe_id: int):
        try:
            pipe = Pipe.objects.select_related("workspace").get(pk=pipe_id)
        except Pipe.DoesNotExist:
            return Response(
                {"error": "ERROR_PIPE_DOES_NOT_EXIST", "detail": "The pipe does not exist."},
                status=404,
            )

        try:
            CoreHandler().check_permissions(
                request.user,
                ListPhasesOperationType.type,
                workspace=pipe.workspace,
                context=pipe,
            )
        except UserNotInWorkspace:
            return Response(
                {"error": "ERROR_USER_NOT_IN_GROUP", "detail": "The user does not belong to this workspace."},
                status=400,
            )

        serializer = CreatePipeFieldSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        field = PipeFieldHandler.create_field(
            pipe=pipe,
            name=serializer.validated_data["name"],
            field_type=serializer.validated_data["field_type"],
            required=serializer.validated_data.get("required", False),
            options=serializer.validated_data.get("options", {}),
        )
        return Response(PipeFieldSerializer(field).data, status=201)


class PipeFieldView(APIView):
    """Update or delete a single field."""

    permission_classes = (IsAuthenticated,)

    def _get_field(self, field_id):
        try:
            return PipeFieldHandler.get_field(field_id)
        except PipeFieldNotFoundError:
            return None

    def patch(self, request, field_id: int):
        field = self._get_field(field_id)
        if field is None:
            return Response(
                {"error": "ERROR_PIPE_FIELD_NOT_FOUND", "detail": "The field does not exist."},
                status=404,
            )

        try:
            CoreHandler().check_permissions(
                request.user,
                ListPhasesOperationType.type,
                workspace=field.pipe.workspace,
                context=field.pipe,
            )
        except UserNotInWorkspace:
            return Response(
                {"error": "ERROR_USER_NOT_IN_GROUP", "detail": "The user does not belong to this workspace."},
                status=400,
            )

        serializer = UpdatePipeFieldSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        field = PipeFieldHandler.update_field(field, **serializer.validated_data)
        return Response(PipeFieldSerializer(field).data)

    def delete(self, request, field_id: int):
        field = self._get_field(field_id)
        if field is None:
            return Response(
                {"error": "ERROR_PIPE_FIELD_NOT_FOUND", "detail": "The field does not exist."},
                status=404,
            )

        try:
            CoreHandler().check_permissions(
                request.user,
                ListPhasesOperationType.type,
                workspace=field.pipe.workspace,
                context=field.pipe,
            )
        except UserNotInWorkspace:
            return Response(
                {"error": "ERROR_USER_NOT_IN_GROUP", "detail": "The user does not belong to this workspace."},
                status=400,
            )

        PipeFieldHandler.delete_field(field)
        return Response(status=204)
