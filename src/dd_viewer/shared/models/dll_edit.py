"""Tools > DLL Edit (tools.dll_edit): names shared by the screen and the service."""
ROUTE = "tools.dll_edit"
DLL, LIST = "dll", "list"                     # what a result holds: the changed DLL, or only the list of changes
KINDS = (DLL, LIST)
TEXT, TEXT16, BYTES = "text", "text16", "bytes"
NUMBERS = ("int32", "float", "double", "int64", "int16", "byte")
EDIT_KINDS = (TEXT, TEXT16, BYTES, *NUMBERS)
SEARCHABLE = NUMBERS[:4]                      # shorter numbers are found everywhere
