from enum import Enum
from dataclasses import dataclass, field
from typing import List, Dict, Optional


class FabricCapacity(Enum):
    F2 = "F2"
    F4 = "F4"
    F8 = "F8"
    F16 = "F16"
    F32 = "F32"
    F64 = "F64"


class ItemType(Enum):
    LAKEHOUSE = "LAKEHOUSE"
    WAREHOUSE = "WAREHOUSE"
    NOTEBOOK = "NOTEBOOK"
    DATAFLOW_GEN2 = "DATAFLOW_GEN2"
    PIPELINE = "PIPELINE"
    EVENTSTREAM = "EVENTSTREAM"
    KQL_DATABASE = "KQL_DATABASE"
    REPORT = "REPORT"
    DATASET = "DATASET"
    DATAMART = "DATAMART"


class WorkspaceState(Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    DELETED = "DELETED"


class LicenseMode(Enum):
    PRO = "PRO"
    PREMIUM = "PREMIUM"
    FABRIC = "FABRIC"


@dataclass
class FabricItem:
    item_id: str
    item_name: str
    item_type: ItemType

    @property
    def is_lakehouse(self) -> bool:
        return self.item_type == ItemType.LAKEHOUSE

    @property
    def is_warehouse(self) -> bool:
        return self.item_type == ItemType.WAREHOUSE

    @property
    def is_notebook(self) -> bool:
        return self.item_type == ItemType.NOTEBOOK

    @property
    def is_pipeline(self) -> bool:
        return self.item_type == ItemType.PIPELINE

    @property
    def is_report(self) -> bool:
        return self.item_type == ItemType.REPORT

    @property
    def is_analytical_item(self) -> bool:
        return self.item_type in (ItemType.LAKEHOUSE, ItemType.WAREHOUSE, ItemType.DATASET)


@dataclass
class FabricWorkspace:
    workspace_id: str
    workspace_name: str
    capacity: FabricCapacity
    license_mode: LicenseMode
    state: WorkspaceState = WorkspaceState.ACTIVE
    _items: Dict[str, FabricItem] = field(default_factory=dict)

    def add_item(self, item: FabricItem) -> None:
        if item.item_id in self._items:
            raise ValueError(f"Item {item.item_id} already exists")
        self._items[item.item_id] = item

    def get_item(self, item_id: str) -> Optional[FabricItem]:
        return self._items.get(item_id)

    @property
    def items(self) -> List[FabricItem]:
        return list(self._items.values())

    @property
    def lakehouses(self) -> List[FabricItem]:
        return [i for i in self._items.values() if i.is_lakehouse]

    @property
    def notebooks(self) -> List[FabricItem]:
        return [i for i in self._items.values() if i.is_notebook]

    @property
    def pipelines(self) -> List[FabricItem]:
        return [i for i in self._items.values() if i.is_pipeline]

    @property
    def reports(self) -> List[FabricItem]:
        return [i for i in self._items.values() if i.is_report]

    @property
    def item_count(self) -> int:
        return len(self._items)

    @property
    def is_fabric_licensed(self) -> bool:
        return self.license_mode == LicenseMode.FABRIC

    @property
    def is_premium(self) -> bool:
        return self.license_mode == LicenseMode.PREMIUM

    def total_items_by_type(self, item_type: ItemType) -> int:
        return sum(1 for i in self._items.values() if i.item_type == item_type)


@dataclass
class FabricCapacityManager:
    manager_id: str
    _workspaces: Dict[str, FabricWorkspace] = field(default_factory=dict)

    def register_workspace(self, ws: FabricWorkspace) -> None:
        if ws.workspace_id in self._workspaces:
            raise ValueError(f"Workspace {ws.workspace_id} already registered")
        self._workspaces[ws.workspace_id] = ws

    def get_workspace(self, workspace_id: str) -> Optional[FabricWorkspace]:
        return self._workspaces.get(workspace_id)

    @property
    def workspaces(self) -> List[FabricWorkspace]:
        return list(self._workspaces.values())

    @property
    def active_workspaces(self) -> List[FabricWorkspace]:
        return [w for w in self._workspaces.values() if w.state == WorkspaceState.ACTIVE]

    def get_workspaces_by_capacity(self, capacity: FabricCapacity) -> List[FabricWorkspace]:
        return [w for w in self._workspaces.values() if w.capacity == capacity]

    @property
    def total_lakehouses(self) -> int:
        return sum(len(w.lakehouses) for w in self._workspaces.values())

    @property
    def total_pipelines(self) -> int:
        return sum(len(w.pipelines) for w in self._workspaces.values())

    @property
    def summary(self) -> dict:
        return {
            "manager_id": self.manager_id,
            "total_workspaces": len(self._workspaces),
            "active_workspaces": len(self.active_workspaces),
            "total_lakehouses": self.total_lakehouses,
            "total_pipelines": self.total_pipelines,
        }
