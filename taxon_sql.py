# Code by Luis Arroyo
# SQL Database for final project 

# to run in command line: python3 taxon_sql.py <nodes.dmp_file> <names.dmp_file>
import sys 
from sqlmodel import Field, SQLModel, create_engine, Session, Relationship # type: ignore


class Taxon(SQLModel, table=True):
  taxon_id: int = Field(primary_key=True)
  parent_tax_id: int | None = Field(default=None, foreign_key="taxon.taxon_id")
  rank: str

  # additional metadata
  embl_code: str | None = None
  division_id: int | None = None
  genetic_code_id: int | None = None
  mitochondrial_genetic_code_id: int | None = None
  genbank_hidden: bool | None = None
  hidden_subtree_root: bool | None = None
  comments: str | None = None

  #self-referential relationship:
  parent: "Taxon" = Relationship(back_populates="children", sa_relationship_kwargs={"remote_side":"Taxon.taxon_id"}) # sa_relation_kwargs takes a dictionary and hands SQLAlchemy a keyword argument
  children: list["Taxon"] = Relationship(back_populates="parent")

  # one-to-many relationship: one taxon, many names
  names: list["TaxonName"]=Relationship(back_populates="taxon")


class TaxonName(SQLModel, table=True):
  id: int | None = Field(default=None, primary_key=True)
  tax_id: int = Field(foreign_key="taxon.taxon_id")
  name_txt: str
  unique_name: str | None = None
  name_class: str

  taxon: Taxon| None = Relationship(back_populates="names")


sqlite_file_name = "taxonomy.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

engine = create_engine(sqlite_url, echo=True)

# import data folder
nodes_file = sys.argv[1]
names_file = sys.argv[2]

def create_db_and_tables():
  SQLModel.metadata.create_all(engine)

def create_taxa():
  with Session(engine) as session:
    with open(nodes_file) as file:
      for line in file:
        row= line.rstrip("\n").removesuffix("\t|").split("\t|\t")
        taxon_id = int(row[0])
        parent_tax_id = int(row[1])
        if parent_tax_id == taxon_id:
          parent_tax_id = None
        taxon = Taxon(
          taxon_id = taxon_id,
          parent_tax_id = parent_tax_id,
          rank = row[2],
        )
        session.add(taxon)

      session.commit()

def create_names():
  with Session(engine) as session:
    with open(names_file) as file:
      for line in file:
        row = line.rstrip("\n").removesuffix("\t|").split("\t|\t")
        taxon_name = TaxonName(
          tax_id = int(row[0]),
          name_txt = row[1],
          unique_name = row[2] or None,
          name_class = row[3],
        )
        session.add(taxon_name)

    session.commit()

def main():
  create_db_and_tables()
  create_taxa()
  create_names()


if __name__ == "__main__":
  main()