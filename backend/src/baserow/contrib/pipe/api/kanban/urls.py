from django.urls import path

from .views import PipeKanbanBoardView

urlpatterns = [
    path(
        "pipe/<int:pipe_id>/kanban/",
        PipeKanbanBoardView.as_view(),
        name="kanban_board",
    ),
]
