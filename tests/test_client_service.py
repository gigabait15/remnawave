import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest

from src.app.clients.service import ClientService, iso_to_naive_utc
from src.core.enums import ClientStatus
from src.remnawave.schemas import RemnaUserCreateSchema, RemnaUserReadSchema


class TestIsoToNaiveUtc:
    def test_none_returns_now_utc(self):
        result = iso_to_naive_utc(None)
        assert result.tzinfo is None
        assert isinstance(result, datetime)

    def test_empty_string_returns_now_utc(self):
        result = iso_to_naive_utc("")
        assert result.tzinfo is None

    def test_iso_with_z_converted_to_naive_utc(self):
        result = iso_to_naive_utc("2024-01-15T12:00:00Z")
        assert result.tzinfo is None
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15
        assert result.hour == 12
        assert result.minute == 0

    def test_iso_with_offset_converted_to_naive_utc(self):
        result = iso_to_naive_utc("2024-01-15T15:00:00+03:00")
        assert result.tzinfo is None
        assert result.hour == 12  # 15 - 3 = 12 UTC


@pytest.mark.asyncio
class TestClientServiceCreateClient:
    async def test_create_client_success(
        self, mock_session, mock_remna_client, sample_remna_user_id
    ):
        mock_remna_client.create_user.return_value = (
            {
                "response": {
                    "uuid": str(sample_remna_user_id),
                    "status": ClientStatus.ACTIVE.value,
                    "expireAt": "2025-02-22T12:00:00Z",
                }
            },
            201,
        )
        created_client = type(
            "Client",
            (),
            {
                "id": uuid.uuid4(),
                "remna_user_id": sample_remna_user_id,
                "status": ClientStatus.ACTIVE,
                "expires_at": datetime.now(timezone.utc).replace(tzinfo=None),
                "created_at": datetime.now(timezone.utc).replace(tzinfo=None),
                "updated_at": datetime.now(timezone.utc).replace(tzinfo=None),
            },
        )()
        mock_crud = AsyncMock()
        mock_crud.create = AsyncMock(return_value=created_client)
        mock_operation_crud = AsyncMock()
        mock_operation_crud.create = AsyncMock()

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud
        service.operation_crud = mock_operation_crud

        result = await service.create_client(
            RemnaUserCreateSchema(username="testuser", days=7)
        )

        assert result is not None
        mock_remna_client.create_user.assert_called_once_with("testuser", 7)
        mock_crud.create.assert_called_once()
        mock_operation_crud.create.assert_called_once()

    async def test_create_client_no_response_returns_none(
        self, mock_session, mock_remna_client
    ):
        mock_remna_client.create_user.return_value = ({"response": None}, 201)

        service = ClientService(mock_session, mock_remna_client)
        result = await service.create_client(
            RemnaUserCreateSchema(username="test", days=7)
        )

        assert result is None

    async def test_create_client_bad_status_returns_none(
        self, mock_session, mock_remna_client, sample_remna_user_id
    ):
        mock_remna_client.create_user.return_value = (
            {
                "response": {
                    "uuid": str(sample_remna_user_id),
                    "status": ClientStatus.ACTIVE.value,
                    "expireAt": "2025-02-22T12:00:00Z",
                }
            },
            400,
        )

        service = ClientService(mock_session, mock_remna_client)
        result = await service.create_client(
            RemnaUserCreateSchema(username="test", days=7)
        )

        assert result is None


@pytest.mark.asyncio
class TestClientServiceDeleteClient:
    async def test_delete_client_not_found_returns_false(
        self, mock_session, mock_remna_client, sample_client_id
    ):
        mock_crud = AsyncMock()
        mock_crud.delete = AsyncMock(return_value=None)

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud

        result = await service.delete_client(sample_client_id)

        assert result is False
        mock_remna_client.delete_user.assert_not_called()

    async def test_delete_client_remna_200_returns_true(
        self, mock_session, mock_remna_client, sample_client, sample_client_id
    ):
        mock_crud = AsyncMock()
        mock_crud.delete = AsyncMock(return_value=sample_client)
        mock_remna_client.delete_user.return_value = ({}, 200)
        mock_operation_crud = AsyncMock()
        mock_operation_crud.create = AsyncMock()

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud
        service.operation_crud = mock_operation_crud

        result = await service.delete_client(sample_client_id)

        assert result is True
        mock_operation_crud.create.assert_called_once()

    async def test_delete_client_remna_non_200_returns_false(
        self, mock_session, mock_remna_client, sample_client, sample_client_id
    ):
        mock_crud = AsyncMock()
        mock_crud.delete = AsyncMock(return_value=sample_client)
        mock_remna_client.delete_user.return_value = ({"error": "Conflict"}, 409)
        mock_operation_crud = AsyncMock()
        mock_operation_crud.create = AsyncMock()

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud
        service.operation_crud = mock_operation_crud

        result = await service.delete_client(sample_client_id)

        assert result is False
        mock_operation_crud.create.assert_called_once()


@pytest.mark.asyncio
class TestClientServiceGetClient:
    async def test_get_client_not_found_returns_none(
        self, mock_session, mock_remna_client, sample_client_id
    ):
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=None)

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud

        result = await service.get_client(sample_client_id)

        assert result is None
        mock_remna_client.get_user.assert_not_called()

    async def test_get_client_success_returns_remna_schema(
        self, mock_session, mock_remna_client, sample_client, sample_client_id
    ):
        remna_response = {
            "uuid": str(sample_client.remna_user_id),
            "id": 1,
            "shortUuid": "short",
            "username": "user",
            "status": "ACTIVE",
            "trafficLimitBytes": 0,
            "trafficLimitStrategy": "no_reset",
            "expireAt": "2025-02-22T12:00:00",
            "trojanPassword": "x",
            "vlessUuid": "v",
            "ssPassword": "s",
            "createdAt": "2024-01-01T00:00:00",
            "updatedAt": "2024-01-01T00:00:00",
            "subscriptionUrl": "https://sub.example.com",
            "userTraffic": {},
        }
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=sample_client)
        mock_remna_client.get_user.return_value = ({"response": remna_response}, 200)

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud

        result = await service.get_client(sample_client_id)

        assert result is not None
        assert isinstance(result, RemnaUserReadSchema)
        assert result.username == "user"


@pytest.mark.asyncio
class TestClientServiceUpdateClient:
    async def test_update_client_not_found_returns_none(
        self, mock_session, mock_remna_client, sample_client_id
    ):
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=None)

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud

        result = await service.update_client(
            sample_client_id, ClientStatus.ACTIVE, days=14
        )

        assert result is None

    async def test_update_client_remna_200_returns_updated(
        self, mock_session, mock_remna_client, sample_client, sample_client_id
    ):
        updated_client = type(
            "Client",
            (),
            {
                "id": sample_client_id,
                "remna_user_id": sample_client.remna_user_id,
                "status": ClientStatus.LIMITED,
                "expires_at": datetime.now(timezone.utc).replace(tzinfo=None),
                "created_at": sample_client.created_at,
                "updated_at": datetime.now(timezone.utc).replace(tzinfo=None),
            },
        )()
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=sample_client)
        mock_crud.update = AsyncMock(return_value=updated_client)
        mock_remna_client.update_user.return_value = (
            {
                "response": {
                    "status": ClientStatus.LIMITED.value,
                    "expireAt": "2025-03-22T12:00:00Z",
                }
            },
            200,
        )
        mock_operation_crud = AsyncMock()
        mock_operation_crud.create = AsyncMock()

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud
        service.operation_crud = mock_operation_crud

        result = await service.update_client(
            sample_client_id, ClientStatus.LIMITED, days=28
        )

        assert result is not None
        mock_operation_crud.create.assert_called_once()

    async def test_update_client_remna_non_200_returns_none(
        self, mock_session, mock_remna_client, sample_client, sample_client_id
    ):
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=sample_client)
        mock_remna_client.update_user.return_value = (
            {"response": {}, "error": "Bad request"},
            400,
        )
        mock_operation_crud = AsyncMock()
        mock_operation_crud.create = AsyncMock()

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud
        service.operation_crud = mock_operation_crud

        result = await service.update_client(
            sample_client_id, ClientStatus.ACTIVE, days=7
        )

        assert result is None


@pytest.mark.asyncio
class TestClientServiceChangeStatusClient:
    async def test_change_status_client_not_found_returns_none(
        self, mock_session, mock_remna_client, sample_client_id
    ):
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=None)

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud

        result = await service.change_status_client(sample_client_id, False)

        assert result is None

    async def test_disable_client_200_returns_true(
        self, mock_session, mock_remna_client, sample_client, sample_client_id
    ):
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=sample_client)
        mock_crud.update = AsyncMock(return_value=sample_client)
        mock_remna_client.disable_user.return_value = ({}, 200)
        mock_operation_crud = AsyncMock()
        mock_operation_crud.create = AsyncMock()

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud
        service.operation_crud = mock_operation_crud

        result = await service.change_status_client(sample_client_id, False)

        assert result is True
        mock_operation_crud.create.assert_called_once()

    async def test_disable_client_non_200_returns_false(
        self, mock_session, mock_remna_client, sample_client, sample_client_id
    ):
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=sample_client)
        mock_remna_client.disable_user.return_value = ({"error": "Error"}, 500)
        mock_operation_crud = AsyncMock()
        mock_operation_crud.create = AsyncMock()

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud
        service.operation_crud = mock_operation_crud

        result = await service.change_status_client(sample_client_id, False)

        assert result is False

    async def test_enable_client_200_returns_true(
        self, mock_session, mock_remna_client, sample_client, sample_client_id
    ):
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=sample_client)
        mock_crud.update = AsyncMock(return_value=sample_client)
        mock_remna_client.enable_user.return_value = ({}, 200)
        mock_operation_crud = AsyncMock()
        mock_operation_crud.create = AsyncMock()

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud
        service.operation_crud = mock_operation_crud

        result = await service.change_status_client(sample_client_id, True)

        assert result is True


@pytest.mark.asyncio
class TestClientServiceGetSubscriptionPageConfig:
    async def test_get_subscription_page_config_not_found_returns_empty(
        self, mock_session, mock_remna_client, sample_client_id
    ):
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=None)

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud

        result = await service.get_subscription_page_config(sample_client_id)

        assert result == ""

    async def test_get_subscription_page_config_success(
        self, mock_session, mock_remna_client, sample_client, sample_client_id
    ):
        url = "https://sub.example.com/link"
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=sample_client)
        mock_remna_client.get_user.return_value = (
            {"response": {"subscriptionUrl": url}},
            200,
        )

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud

        result = await service.get_subscription_page_config(sample_client_id)

        assert result == url


@pytest.mark.asyncio
class TestClientServiceRotateSubscription:
    async def test_rotate_subscription_not_found_returns_empty(
        self, mock_session, mock_remna_client, sample_client_id
    ):
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=None)

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud

        result = await service.rotate_subscription(sample_client_id)

        assert result == ""

    async def test_rotate_subscription_200_returns_new_url(
        self, mock_session, mock_remna_client, sample_client, sample_client_id
    ):
        new_url = "https://sub.example.com/new"
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=sample_client)
        mock_remna_client.revoke_subscription.return_value = (
            {"response": {"subscriptionUrl": new_url}},
            200,
        )
        mock_operation_crud = AsyncMock()
        mock_operation_crud.create = AsyncMock()

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud
        service.operation_crud = mock_operation_crud

        result = await service.rotate_subscription(sample_client_id)

        assert result == new_url
        mock_operation_crud.create.assert_called_once()

    async def test_rotate_subscription_non_200_returns_empty(
        self, mock_session, mock_remna_client, sample_client, sample_client_id
    ):
        mock_crud = AsyncMock()
        mock_crud.get = AsyncMock(return_value=sample_client)
        mock_remna_client.revoke_subscription.return_value = (
            {"error": "Failed"},
            500,
        )
        mock_operation_crud = AsyncMock()
        mock_operation_crud.create = AsyncMock()

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud
        service.operation_crud = mock_operation_crud

        result = await service.rotate_subscription(sample_client_id)

        assert result == ""


@pytest.mark.asyncio
class TestClientServiceTaskBlockUsersForExpiresAt:
    async def test_task_block_users_returns_true_when_clients_exist(
        self, mock_session, mock_remna_client, sample_client
    ):
        mock_crud = AsyncMock()
        mock_crud.get_all_user_for_expires_at = AsyncMock(
            return_value=[sample_client]
        )
        mock_crud.get = AsyncMock(return_value=sample_client)
        mock_crud.update = AsyncMock(return_value=sample_client)
        mock_remna_client.disable_user.return_value = ({}, 200)
        mock_operation_crud = AsyncMock()
        mock_operation_crud.create = AsyncMock()

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud
        service.operation_crud = mock_operation_crud

        result = await service.task_block_users_for_expires_at()

        assert result is True

    async def test_task_block_users_returns_true_when_no_clients(
        self, mock_session, mock_remna_client
    ):
        mock_crud = AsyncMock()
        mock_crud.get_all_user_for_expires_at = AsyncMock(return_value=[])

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud

        result = await service.task_block_users_for_expires_at()

        assert result is True

    async def test_task_block_users_exception_returns_false(
        self, mock_session, mock_remna_client
    ):
        mock_crud = AsyncMock()
        mock_crud.get_all_user_for_expires_at = AsyncMock(
            side_effect=RuntimeError("db error")
        )

        service = ClientService(mock_session, mock_remna_client)
        service.crud = mock_crud

        result = await service.task_block_users_for_expires_at()

        assert result is False
