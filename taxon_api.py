# taxon_api.py
# FastAPI backend for the NCBI Taxonomy project.
# Run with:  uvicorn taxon_api:app --reload
# Requires taxonomy.db built by:  python3 taxonomyapp.py nodes.dmp names.dmp
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlmodel import Field, Session, SQLModel, create_engine, func, select

SCIENTIFIC = "scientific name"


# Table definitions must match taxonomyapp.py (same table names / columns).
class Taxon(SQLModel, table=True):
  taxon_id: int = Field(primary_key=True)
  parent_tax_id: int | None = Field(default=None, foreign_key="taxon.taxon_id")
  rank: str


class TaxonName(SQLModel, table=True):
  id: int | None = Field(default=None, primary_key=True)
  tax_id: int = Field(foreign_key="taxon.taxon_id", index=True)
  name_txt: str
  unique_name: str | None = None
  name_class: str


engine = create_engine(
  "sqlite:///taxonomy.db", connect_args={"check_same_thread": False}
)


def get_session():
  with Session(engine) as session:
    yield session


app = FastAPI(title="Taxonomy API")


def scientific_name_of(session: Session, tax_id: int) -> str | None:
  return session.exec(
    select(TaxonName.name_txt).where(
      TaxonName.tax_id == tax_id, TaxonName.name_class == SCIENTIFIC
    )
  ).first()


@app.get("/taxa")
def get_taxon(tax_id: int, session: Session = Depends(get_session)):
  taxon = session.get(Taxon, tax_id)
  if taxon is None:
    raise HTTPException(status_code=404, detail=f"Taxon {tax_id} not found")

  # Names (flag the scientific one)
  names = session.exec(select(TaxonName).where(TaxonName.tax_id == tax_id)).all()
  name_list = [
    {
      "name_txt": n.name_txt,
      "unique_name": n.unique_name,
      "name_class": n.name_class,
      "is_scientific": n.name_class == SCIENTIFIC,
    }
    for n in names
  ]
  scientific = next((n.name_txt for n in names if n.name_class == SCIENTIFIC), None)

  # Parent
  parent = None
  if taxon.parent_tax_id is not None:
      parent = {
        "tax_id": taxon.parent_tax_id,
        "scientific_name": scientific_name_of(session, taxon.parent_tax_id),
      }

  # Children, with their scientific names (single query)
  child_rows = session.exec(
    select(Taxon, TaxonName.name_txt)
    .join(
      TaxonName,
      (TaxonName.tax_id == Taxon.taxon_id)
      & (TaxonName.name_class == SCIENTIFIC),
      isouter=True,
    )
    .where(Taxon.parent_tax_id == tax_id)
    .order_by(Taxon.taxon_id)
  ).all()
  children = [
    {"tax_id": c.taxon_id, "rank": c.rank, "scientific_name": sci}
    for c, sci in child_rows
  ]

  return {
    "tax_id": taxon.taxon_id,
    "rank": taxon.rank,
    "scientific_name": scientific,
    "parent": parent,
    "names": name_list,
    "children": children,
  }


@app.get("/search")
def search_taxa(
  keyword: str,
  mode: Literal["contains", "starts with", "ends with"] = "contains",
  page: int = Query(1, ge=1),
  per_page: int = Query(10, ge=1, le=100),
  session: Session = Depends(get_session),
):
  if mode == "contains":
    condition = TaxonName.name_txt.contains(keyword, autoescape=True)
  elif mode == "starts with":
    condition = TaxonName.name_txt.startswith(keyword, autoescape=True)
  else:
    condition = TaxonName.name_txt.endswith(keyword, autoescape=True)

  total_count = session.exec(
    select(func.count()).select_from(TaxonName).where(condition)
  ).one()

  rows = session.exec(
    select(TaxonName)
    .where(condition)
    .order_by(TaxonName.tax_id, TaxonName.id)
    .offset((page - 1) * per_page)
    .limit(per_page)
  ).all()

  return {
    "keyword": keyword,
    "mode": mode,
    "page": page,
    "per_page": per_page,
    "total_count": total_count,
    "prev_page": page > 1,
    "next_page": page * per_page < total_count,
    "results": [
      {"tax_id": r.tax_id, "name_txt": r.name_txt, "name_class": r.name_class}
      for r in rows
    ],
  }