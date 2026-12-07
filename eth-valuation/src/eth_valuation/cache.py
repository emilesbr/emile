"""Cache local Parquet par source, idempotent et reprenable.

Chaque jeu de données vit dans ``data/raw/<source>/<nom>.parquet`` avec un
fichier ``<nom>.meta.json`` : date d'extraction, URL ou requête, dernière date
couverte, nombre de lignes. Une nouvelle extraction est *fusionnée* avec le
cache (clé = colonnes d'index), la valeur la plus récente l'emporte : relancer
ne duplique rien, et une extraction interrompue reprend à ``last_date``.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from . import config


@dataclass(frozen=True)
class Dataset:
    source: str
    name: str
    keys: tuple[str, ...] = ("date",)
    root: Path | None = None

    @property
    def dir(self) -> Path:
        return (self.root or config.RAW) / self.source

    @property
    def path(self) -> Path:
        return self.dir / f"{self.name}.parquet"

    @property
    def meta_path(self) -> Path:
        return self.dir / f"{self.name}.meta.json"

    def exists(self) -> bool:
        return self.path.exists()

    def read(self) -> pd.DataFrame:
        return pd.read_parquet(self.path) if self.exists() else pd.DataFrame()

    def meta(self) -> dict:
        return json.loads(self.meta_path.read_text()) if self.meta_path.exists() else {}

    def last_date(self) -> pd.Timestamp | None:
        df = self.read()
        if df.empty or "date" not in df:
            return None
        return pd.Timestamp(df["date"].max())

    def merge_write(self, new: pd.DataFrame, origin: str) -> pd.DataFrame:
        """Fusionne ``new`` avec le cache et écrit les deux fichiers."""
        old = self.read()
        df = pd.concat([old, new], ignore_index=True) if not old.empty else new.copy()
        df = df.drop_duplicates(subset=list(self.keys), keep="last")
        df = df.sort_values(list(self.keys)).reset_index(drop=True)
        self.dir.mkdir(parents=True, exist_ok=True)
        # écriture atomique : un lecteur concurrent ou une interruption ne voit jamais
        # un fichier à moitié écrit (constaté sur le backfill MEV-Boost)
        tmp = self.path.with_name(self.path.name + ".tmp")
        df.to_parquet(tmp, index=False)
        tmp.replace(self.path)
        meta = {
            "source": self.source,
            "dataset": self.name,
            "origin": origin,
            "extracted_at": pd.Timestamp.now(tz="UTC").isoformat(),
            "rows": int(len(df)),
        }
        if "date" in df and len(df):
            meta["first_date"] = str(pd.Timestamp(df["date"].min()).date())
            meta["last_date"] = str(pd.Timestamp(df["date"].max()).date())
        self.meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False))
        return df


def to_utc_day(s: pd.Series, unit: str | None = None) -> pd.Series:
    """Convertit des horodatages (texte ISO ou epoch) en jour UTC à minuit."""
    t = pd.to_datetime(s, unit=unit, utc=True) if unit else pd.to_datetime(s, utc=True)
    return t.dt.floor("D")
