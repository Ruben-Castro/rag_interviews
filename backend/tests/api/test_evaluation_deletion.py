from uuid import UUID, uuid4

from app.api.v1.endpoints.evaluations import delete_run


class RunningEvaluationRepository:
    def __init__(self) -> None:
        self.deleted: UUID | None = None

    def delete_run(self, run_id: UUID) -> bool:
        self.deleted = run_id
        return True


def test_delete_endpoint_allows_running_evaluation_cancellation() -> None:
    repository = RunningEvaluationRepository()
    run_id = uuid4()

    response = delete_run(run_id, repository=repository)

    assert response.status_code == 204
    assert repository.deleted == run_id
