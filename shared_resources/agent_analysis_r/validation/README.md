# Validation records

One YAML file per record, `V001.yaml`, `V002.yaml`, ..., in the shape of the
contract's `schemas/validation-record.schema.yaml`. A record ties a check to the
implementation checked: the source file under `R/`, its sha256, the release and
the commit. It is never edited; a later check is a new record that names the one
it supersedes. `python3 /contract/tools/validation_status.py <this repository>`
says which files a current record covers. Scripts and tables the check produced
go beside the record and are named in its `evidence`.
