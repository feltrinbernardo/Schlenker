"""Windows Credential Manager access for the local FBS Brain MCP launcher."""

from __future__ import annotations

import argparse
import ctypes
import getpass
import hashlib
import json
import os
import secrets
import sys
from ctypes import wintypes
from uuid import uuid4


DEFAULT_TARGET = "FBS-Brain-MCP/Schlenker/Codex-Laptop"
CRED_TYPE_GENERIC = 1
CRED_PERSIST_LOCAL_MACHINE = 2


class FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]


class CREDENTIALW(ctypes.Structure):
    _fields_ = [
        ("Flags", wintypes.DWORD),
        ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR),
        ("Comment", wintypes.LPWSTR),
        ("LastWritten", FILETIME),
        ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
        ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR),
        ("UserName", wintypes.LPWSTR),
    ]


def _api():
    if sys.platform != "win32":
        raise RuntimeError("Windows Credential Manager is required for live credentials")
    library = ctypes.WinDLL("Advapi32.dll", use_last_error=True)
    pointer = ctypes.POINTER(CREDENTIALW)
    library.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(pointer)]
    library.CredReadW.restype = wintypes.BOOL
    library.CredWriteW.argtypes = [ctypes.POINTER(CREDENTIALW), wintypes.DWORD]
    library.CredWriteW.restype = wintypes.BOOL
    library.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
    library.CredDeleteW.restype = wintypes.BOOL
    library.CredFree.argtypes = [ctypes.c_void_p]
    return library, pointer


def read_token(target: str = DEFAULT_TARGET) -> str:
    if os.environ.get("FBS_BRAIN_MCP_ALLOW_ENV_TOKEN") == "1":
        value = os.environ.get("FBS_BRAIN_MCP_TOKEN", "")
        if value:
            return value
    library, pointer = _api()
    credential = pointer()
    if not library.CredReadW(target, CRED_TYPE_GENERIC, 0, ctypes.byref(credential)):
        raise RuntimeError("FBS Brain credential is not present in Windows Credential Manager")
    try:
        size = credential.contents.CredentialBlobSize
        blob = ctypes.string_at(credential.contents.CredentialBlob, size)
        token = blob.decode("utf-16-le")
        if not token:
            raise RuntimeError("FBS Brain credential is empty")
        return token
    finally:
        library.CredFree(credential)


def write_token(token: str, target: str = DEFAULT_TARGET, username: str = "codex-laptop") -> None:
    if not token:
        raise ValueError("Credential must not be empty")
    library, _ = _api()
    blob = token.encode("utf-16-le")
    buffer = (ctypes.c_ubyte * len(blob)).from_buffer_copy(blob)
    credential = CREDENTIALW(
        0,
        CRED_TYPE_GENERIC,
        target,
        "Revocable FBS Brain MCP device credential",
        FILETIME(),
        len(blob),
        ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ubyte)),
        CRED_PERSIST_LOCAL_MACHINE,
        0,
        None,
        None,
        username,
    )
    if not library.CredWriteW(ctypes.byref(credential), 0):
        raise ctypes.WinError(ctypes.get_last_error())


def delete_token(target: str = DEFAULT_TARGET) -> None:
    library, _ = _api()
    if not library.CredDeleteW(target, CRED_TYPE_GENERIC, 0):
        error = ctypes.get_last_error()
        if error != 1168:
            raise ctypes.WinError(error)


def main() -> int:
    parser = argparse.ArgumentParser(description="Store the Brain device token securely")
    parser.add_argument("operation", choices=("provision", "set", "delete", "status"))
    parser.add_argument("--target", default=DEFAULT_TARGET)
    args = parser.parse_args()
    if args.operation == "provision":
        try:
            read_token(args.target)
        except RuntimeError:
            pass
        else:
            raise SystemExit("Credential target already exists; revoke it before replacement")
        credential_id = str(uuid4())
        token = f"{credential_id}.{secrets.token_urlsafe(32)}"
        token_sha256 = hashlib.sha256(token.encode("utf-8")).hexdigest()
        write_token(token, args.target)
        del token
        print(
            json.dumps(
                {
                    "credential_id": credential_id,
                    "token_sha256": token_sha256,
                    "credential_target": args.target,
                },
                separators=(",", ":"),
            )
        )
    elif args.operation == "set":
        first = getpass.getpass("Brain device token: ")
        second = getpass.getpass("Confirm token: ")
        if first != second:
            raise SystemExit("Tokens do not match")
        write_token(first, args.target)
        print("Credential stored in Windows Credential Manager")
    elif args.operation == "delete":
        delete_token(args.target)
        print("Credential removed from Windows Credential Manager")
    else:
        try:
            read_token(args.target)
        except RuntimeError:
            print("missing")
            return 1
        print("present")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
