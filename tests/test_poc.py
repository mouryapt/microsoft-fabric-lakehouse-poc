import pytest
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fabric.workspace_manager import (
    FabricCapacity, ItemType, WorkspaceState, LicenseMode,
    FabricItem, FabricWorkspace, FabricCapacityManager
)
from onelake.delta_table_manager import (
    TableFormat, PartitionStrategy, OptimizeStatus, ZOrderColumn,
    OneLakeTable, TableOptimizeRun, OneLakeTableManager
)


def make_item(iid="I1", iname="bronze_lakehouse", itype=ItemType.LAKEHOUSE):
    return FabricItem(iid, iname, itype)

def make_workspace(wid="WS1", wname="analytics-ws", cap=FabricCapacity.F8, lic=LicenseMode.FABRIC):
    return FabricWorkspace(wid, wname, cap, lic)


def test_item_is_lakehouse():
    item = make_item(itype=ItemType.LAKEHOUSE)
    assert item.is_lakehouse

def test_item_is_not_lakehouse():
    item = make_item(itype=ItemType.NOTEBOOK)
    assert not item.is_lakehouse

def test_item_is_warehouse():
    item = make_item(itype=ItemType.WAREHOUSE)
    assert item.is_warehouse

def test_item_is_notebook():
    item = make_item(itype=ItemType.NOTEBOOK)
    assert item.is_notebook

def test_item_is_pipeline():
    item = make_item(itype=ItemType.PIPELINE)
    assert item.is_pipeline

def test_item_is_report():
    item = make_item(itype=ItemType.REPORT)
    assert item.is_report

def test_item_is_analytical_lakehouse():
    item = make_item(itype=ItemType.LAKEHOUSE)
    assert item.is_analytical_item

def test_item_is_analytical_warehouse():
    item = make_item(itype=ItemType.WAREHOUSE)
    assert item.is_analytical_item

def test_item_is_analytical_dataset():
    item = make_item(itype=ItemType.DATASET)
    assert item.is_analytical_item

def test_item_not_analytical_notebook():
    item = make_item(itype=ItemType.NOTEBOOK)
    assert not item.is_analytical_item

def test_workspace_add_and_get_item():
    ws = make_workspace()
    item = make_item("I1")
    ws.add_item(item)
    assert ws.get_item("I1") is item

def test_workspace_add_duplicate_raises():
    ws = make_workspace()
    ws.add_item(make_item("I1"))
    with pytest.raises(ValueError):
        ws.add_item(make_item("I1"))

def test_workspace_lakehouses():
    ws = make_workspace()
    ws.add_item(make_item("I1", itype=ItemType.LAKEHOUSE))
    ws.add_item(make_item("I2", itype=ItemType.NOTEBOOK))
    assert len(ws.lakehouses) == 1

def test_workspace_notebooks():
    ws = make_workspace()
    ws.add_item(make_item("I1", itype=ItemType.NOTEBOOK))
    assert len(ws.notebooks) == 1

def test_workspace_pipelines():
    ws = make_workspace()
    ws.add_item(make_item("I1", itype=ItemType.PIPELINE))
    assert len(ws.pipelines) == 1

def test_workspace_reports():
    ws = make_workspace()
    ws.add_item(make_item("I1", itype=ItemType.REPORT))
    assert len(ws.reports) == 1

def test_workspace_item_count():
    ws = make_workspace()
    ws.add_item(make_item("I1"))
    ws.add_item(make_item("I2", itype=ItemType.NOTEBOOK))
    assert ws.item_count == 2

def test_workspace_is_fabric_licensed():
    ws = make_workspace(lic=LicenseMode.FABRIC)
    assert ws.is_fabric_licensed

def test_workspace_not_fabric_licensed():
    ws = make_workspace(lic=LicenseMode.PRO)
    assert not ws.is_fabric_licensed

def test_workspace_is_premium():
    ws = make_workspace(lic=LicenseMode.PREMIUM)
    assert ws.is_premium

def test_workspace_not_premium():
    ws = make_workspace(lic=LicenseMode.FABRIC)
    assert not ws.is_premium

def test_workspace_total_items_by_type():
    ws = make_workspace()
    ws.add_item(make_item("I1", itype=ItemType.LAKEHOUSE))
    ws.add_item(make_item("I2", itype=ItemType.LAKEHOUSE))
    ws.add_item(make_item("I3", itype=ItemType.NOTEBOOK))
    assert ws.total_items_by_type(ItemType.LAKEHOUSE) == 2

def test_workspace_get_none_missing():
    ws = make_workspace()
    assert ws.get_item("MISSING") is None

def test_capacity_manager_register_and_get():
    mgr = FabricCapacityManager("MGR1")
    ws = make_workspace("WS1")
    mgr.register_workspace(ws)
    assert mgr.get_workspace("WS1") is ws

def test_capacity_manager_duplicate_raises():
    mgr = FabricCapacityManager("MGR1")
    mgr.register_workspace(make_workspace("WS1"))
    with pytest.raises(ValueError):
        mgr.register_workspace(make_workspace("WS1"))

def test_capacity_manager_active_workspaces():
    mgr = FabricCapacityManager("MGR1")
    ws1 = make_workspace("WS1")
    ws2 = FabricWorkspace("WS2", "paused-ws", FabricCapacity.F4, LicenseMode.PRO, WorkspaceState.PAUSED)
    mgr.register_workspace(ws1)
    mgr.register_workspace(ws2)
    assert len(mgr.active_workspaces) == 1

def test_capacity_manager_get_by_capacity():
    mgr = FabricCapacityManager("MGR1")
    ws1 = make_workspace("WS1", cap=FabricCapacity.F8)
    ws2 = make_workspace("WS2", cap=FabricCapacity.F16)
    mgr.register_workspace(ws1)
    mgr.register_workspace(ws2)
    f8_ws = mgr.get_workspaces_by_capacity(FabricCapacity.F8)
    assert len(f8_ws) == 1

def test_capacity_manager_total_lakehouses():
    mgr = FabricCapacityManager("MGR1")
    ws = make_workspace("WS1")
    ws.add_item(make_item("I1", itype=ItemType.LAKEHOUSE))
    ws.add_item(make_item("I2", itype=ItemType.LAKEHOUSE))
    mgr.register_workspace(ws)
    assert mgr.total_lakehouses == 2

def test_capacity_manager_total_pipelines():
    mgr = FabricCapacityManager("MGR1")
    ws = make_workspace("WS1")
    ws.add_item(make_item("I1", itype=ItemType.PIPELINE))
    mgr.register_workspace(ws)
    assert mgr.total_pipelines == 1

def test_capacity_manager_summary_keys():
    mgr = FabricCapacityManager("MGR1")
    s = mgr.summary
    assert "manager_id" in s
    assert "total_workspaces" in s
    assert "total_lakehouses" in s

def make_table(tid="T1", tname="bronze_orders", fmt=TableFormat.DELTA,
               part=PartitionStrategy.DATE, schema="dbo"):
    return OneLakeTable(tid, tname, fmt, part, schema)

def test_table_is_delta():
    t = make_table(fmt=TableFormat.DELTA)
    assert t.is_delta

def test_table_not_delta():
    t = make_table(fmt=TableFormat.PARQUET)
    assert not t.is_delta

def test_table_is_partitioned():
    t = make_table(part=PartitionStrategy.DATE)
    assert t.is_partitioned

def test_table_not_partitioned():
    t = make_table(part=PartitionStrategy.NONE)
    assert not t.is_partitioned

def test_table_is_date_partitioned():
    t = make_table(part=PartitionStrategy.DATE)
    assert t.is_date_partitioned

def test_table_not_date_partitioned():
    t = make_table(part=PartitionStrategy.MONTH)
    assert not t.is_date_partitioned

def test_table_partition_key_count_none():
    t = make_table(part=PartitionStrategy.NONE)
    assert t.partition_key_count == 0

def test_table_partition_key_count_default():
    t = make_table(part=PartitionStrategy.DATE)
    assert t.partition_key_count == 1

def test_table_partition_key_count_with_cols():
    t = make_table(part=PartitionStrategy.HASH)
    t.partition_columns = ["region", "year"]
    assert t.partition_key_count == 2

def test_table_add_column():
    t = make_table()
    t.add_column("order_id")
    assert t.column_count == 1

def test_table_add_duplicate_column_raises():
    t = make_table()
    t.add_column("order_id")
    with pytest.raises(ValueError):
        t.add_column("order_id")

def test_table_column_count():
    t = make_table()
    t.add_column("col1")
    t.add_column("col2")
    assert t.column_count == 2

def make_optimize_run(rid="OPT1", tname="orders", before=100, after=10):
    return TableOptimizeRun(rid, tname, before, after)

def test_optimize_run_is_complete():
    r = make_optimize_run()
    assert r.is_complete

def test_optimize_run_not_complete():
    r = TableOptimizeRun("OPT1", "orders", 100, 10, OptimizeStatus.FAILED)
    assert not r.is_complete

def test_optimize_run_compaction_ratio():
    r = make_optimize_run(before=100, after=10)
    assert r.compaction_ratio == pytest.approx(10.0)

def test_optimize_run_compaction_ratio_zero_after():
    r = TableOptimizeRun("OPT1", "orders", 100, 0)
    assert r.compaction_ratio == 1.0

def test_optimize_run_files_removed():
    r = make_optimize_run(before=100, after=25)
    assert r.files_removed == 75

def test_table_manager_register_and_get():
    mgr = OneLakeTableManager("TM1")
    t = make_table("T1")
    mgr.register_table(t)
    assert mgr.get_table("T1") is t

def test_table_manager_duplicate_raises():
    mgr = OneLakeTableManager("TM1")
    mgr.register_table(make_table("T1"))
    with pytest.raises(ValueError):
        mgr.register_table(make_table("T1"))

def test_table_manager_delta_tables():
    mgr = OneLakeTableManager("TM1")
    mgr.register_table(make_table("T1", fmt=TableFormat.DELTA))
    mgr.register_table(make_table("T2", fmt=TableFormat.PARQUET))
    assert len(mgr.delta_tables) == 1

def test_table_manager_partitioned_tables():
    mgr = OneLakeTableManager("TM1")
    mgr.register_table(make_table("T1", part=PartitionStrategy.DATE))
    mgr.register_table(make_table("T2", part=PartitionStrategy.NONE))
    assert len(mgr.partitioned_tables) == 1

def test_table_manager_add_optimize_run():
    mgr = OneLakeTableManager("TM1")
    r = make_optimize_run("OPT1")
    mgr.add_optimize_run(r)
    assert mgr.get_optimize_run("OPT1") is r

def test_table_manager_duplicate_optimize_run_raises():
    mgr = OneLakeTableManager("TM1")
    mgr.add_optimize_run(make_optimize_run("OPT1"))
    with pytest.raises(ValueError):
        mgr.add_optimize_run(make_optimize_run("OPT1"))

def test_table_manager_successful_optimizations():
    mgr = OneLakeTableManager("TM1")
    r1 = make_optimize_run("OPT1")
    r2 = TableOptimizeRun("OPT2", "orders", 100, 10, OptimizeStatus.FAILED)
    mgr.add_optimize_run(r1)
    mgr.add_optimize_run(r2)
    assert len(mgr.successful_optimizations) == 1

def test_table_manager_average_compaction_ratio():
    mgr = OneLakeTableManager("TM1")
    mgr.add_optimize_run(TableOptimizeRun("OPT1", "t1", 100, 10))
    mgr.add_optimize_run(TableOptimizeRun("OPT2", "t2", 50, 5))
    assert mgr.average_compaction_ratio == pytest.approx(10.0)

def test_table_manager_average_compaction_no_runs():
    mgr = OneLakeTableManager("TM1")
    assert mgr.average_compaction_ratio == 1.0

def test_table_manager_summary_keys():
    mgr = OneLakeTableManager("TM1")
    s = mgr.summary
    assert "manager_id" in s
    assert "delta_tables" in s
    assert "average_compaction_ratio" in s

def test_fabric_capacity_enum():
    assert FabricCapacity.F64.value == "F64"

def test_item_type_kql():
    item = FabricItem("I1", "kql_db", ItemType.KQL_DATABASE)
    assert item.item_type == ItemType.KQL_DATABASE
    assert not item.is_analytical_item

def test_zorder_column():
    z = ZOrderColumn(["col1", "col2"])
    assert len(z.columns) == 2

def test_table_format_enum():
    assert TableFormat.ORC.value == "ORC"
