from enum import Enum
from dataclasses import dataclass, field
from typing import List, Dict, Optional


class TableFormat(Enum):
    DELTA = "DELTA"
    PARQUET = "PARQUET"
    CSV = "CSV"
    JSON = "JSON"
    ORC = "ORC"


class PartitionStrategy(Enum):
    DATE = "DATE"
    MONTH = "MONTH"
    YEAR = "YEAR"
    HASH = "HASH"
    RANGE = "RANGE"
    NONE = "NONE"


class OptimizeStatus(Enum):
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass
class ZOrderColumn:
    columns: List[str]


@dataclass
class OneLakeTable:
    table_id: str
    table_name: str
    format: TableFormat
    partition_strategy: PartitionStrategy
    schema_name: str
    _columns: List[str] = field(default_factory=list)
    partition_columns: List[str] = field(default_factory=list)

    @property
    def is_delta(self) -> bool:
        return self.format == TableFormat.DELTA

    @property
    def is_partitioned(self) -> bool:
        return self.partition_strategy != PartitionStrategy.NONE

    @property
    def is_date_partitioned(self) -> bool:
        return self.partition_strategy == PartitionStrategy.DATE

    @property
    def partition_key_count(self) -> int:
        if self.partition_strategy == PartitionStrategy.NONE:
            return 0
        if self.partition_columns:
            return len(self.partition_columns)
        return 1

    def add_column(self, column: str) -> None:
        if column in self._columns:
            raise ValueError(f"Column {column} already exists")
        self._columns.append(column)

    @property
    def column_count(self) -> int:
        return len(self._columns)


@dataclass
class TableOptimizeRun:
    run_id: str
    table_name: str
    files_before: int
    files_after: int
    status: OptimizeStatus = OptimizeStatus.COMPLETED

    @property
    def is_complete(self) -> bool:
        return self.status == OptimizeStatus.COMPLETED

    @property
    def compaction_ratio(self) -> float:
        if self.files_after > 0:
            return self.files_before / self.files_after
        return 1.0

    @property
    def files_removed(self) -> int:
        return self.files_before - self.files_after


@dataclass
class OneLakeTableManager:
    manager_id: str
    _tables: Dict[str, OneLakeTable] = field(default_factory=dict)
    _optimize_runs: Dict[str, TableOptimizeRun] = field(default_factory=dict)

    def register_table(self, table: OneLakeTable) -> None:
        if table.table_id in self._tables:
            raise ValueError(f"Table {table.table_id} already registered")
        self._tables[table.table_id] = table

    def get_table(self, table_id: str) -> Optional[OneLakeTable]:
        return self._tables.get(table_id)

    @property
    def tables(self) -> List[OneLakeTable]:
        return list(self._tables.values())

    @property
    def delta_tables(self) -> List[OneLakeTable]:
        return [t for t in self._tables.values() if t.is_delta]

    @property
    def partitioned_tables(self) -> List[OneLakeTable]:
        return [t for t in self._tables.values() if t.is_partitioned]

    def add_optimize_run(self, run: TableOptimizeRun) -> None:
        if run.run_id in self._optimize_runs:
            raise ValueError(f"Optimize run {run.run_id} already exists")
        self._optimize_runs[run.run_id] = run

    def get_optimize_run(self, run_id: str) -> Optional[TableOptimizeRun]:
        return self._optimize_runs.get(run_id)

    @property
    def successful_optimizations(self) -> List[TableOptimizeRun]:
        return [r for r in self._optimize_runs.values() if r.is_complete]

    @property
    def average_compaction_ratio(self) -> float:
        completed = self.successful_optimizations
        if not completed:
            return 1.0
        return sum(r.compaction_ratio for r in completed) / len(completed)

    @property
    def summary(self) -> dict:
        return {
            "manager_id": self.manager_id,
            "total_tables": len(self._tables),
            "delta_tables": len(self.delta_tables),
            "partitioned_tables": len(self.partitioned_tables),
            "optimize_runs": len(self._optimize_runs),
            "successful_optimizations": len(self.successful_optimizations),
            "average_compaction_ratio": self.average_compaction_ratio,
        }
