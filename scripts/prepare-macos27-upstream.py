#!/usr/bin/env python3
"""Check the integration pins; optionally prepare disposable build sources."""
import argparse
import json
from pathlib import Path
import subprocess

DEVICE = Path(__file__).resolve().parents[1]
RECIPE = DEVICE / "integration/macos27"
LOCK = json.loads((RECIPE / "lock.json").read_text())


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def require_equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: got {actual}, expected {expected}")


def check(core, uefi):
    git(core, "cat-file", "-e", LOCK["core"] + "^{commit}")
    for commit in LOCK["prs"].values():
        git(core, "merge-base", "--is-ancestor", commit, LOCK["core"])
    for path, pin in LOCK["core_modules"].items():
        require_equal(git(core, "ls-tree", LOCK["core"], "--", path).split()[2], pin, path)
    require_equal(git(DEVICE, "ls-tree", "HEAD", "--", "drivers/Ath12kWifi").split()[2],
                  LOCK["ath12k"], "Ath12kWifi device pin")
    git(uefi, "cat-file", "-e", LOCK["uefi"] + "^{commit}")
    print("Core PR ancestry, GPU/prelink gitlinks, Wi-Fi gitlink and UEFI pin verified.")


def clone_at(source, destination, revision, local=False):
    if local:
        subprocess.run(["git", "clone", "--quiet", "--no-checkout", str(source), str(destination)],
                       check=True)
    else:
        destination.mkdir()
        git(destination, "init", "--quiet")
        git(destination, "remote", "add", "origin", str(source))
        git(destination, "fetch", "--quiet", "--depth=1", "origin", revision)
    git(destination, "remote", "set-url", "--push", "origin", "disabled://build-source")
    git(destination, "checkout", "--quiet", "--detach", revision)
    require_equal(git(destination, "rev-parse", "HEAD"), revision, str(destination))


def apply(repo, name):
    patch = str(RECIPE / name)
    git(repo, "apply", "--check", patch)
    git(repo, "apply", patch)


def prepare(source_core, source_uefi, stage):
    if stage.exists():
        raise ValueError("Choose a new build directory; existing workspaces are never overwritten.")
    stage.mkdir(mode=0o700)
    core, uefi = stage / "UniXNU", stage / "uefi"
    clone_at(source_core, core, LOCK["core"], local=True)
    clone_at(source_uefi, uefi, LOCK["uefi"], local=True)
    apply(core, "core-build.patch")
    apply(core, "core-pr372-kqueue-wl-discover-only.patch")
    apply(core, "core-pr373-darwin26-syscalls.patch")
    git(core, "submodule", "update", "--init", "--depth=1", "--", "drivers/AdrenoMetal")
    metal = core / "drivers/AdrenoMetal"
    require_equal(git(metal, "rev-parse", "HEAD"), LOCK["core_modules"]["drivers/AdrenoMetal"],
                  "AdrenoMetal checkout before CGL compatibility patch")
    apply(metal, "adreno-metal-cgl.patch")
    apply(metal, "adreno-metal-photos-sdr.patch")
    apply(metal, "adreno-metal-preview-alpha.patch")
    apply(metal, "adreno-metal-weather-sdr.patch")
    apply(metal, "adreno-metal-pr87-function-constant.patch")
    apply(metal, "adreno-metal-pr88-caps-selectors.patch")
    apply(metal, "adreno-metal-pr89-reflection-cache.patch")
    apply(metal, "adreno-metal-pr90-sandbox-ir3-cache.patch")
    git(core, "submodule", "update", "--init", "--depth=1", "--", "drivers/Adreno740")
    adreno = core / "drivers/Adreno740"
    require_equal(git(adreno, "rev-parse", "HEAD"), LOCK["core_modules"]["drivers/Adreno740"],
                  "Adreno740 checkout before bounded snapshot patch")
    apply(adreno, "adreno740-pr34-bounded-snapshot.patch")
    options = ["--device", str(DEVICE), "--os", "macos-27.3-26C5035r", "--uefi", str(uefi)]
    for name, revision in LOCK["companions"].items():
        repo = stage / name
        clone_at(f"https://github.com/UniXNU/{name}.git", repo, revision)
        if name == "GopFramebuffer":
            apply(repo, "gop-fence.patch")
        options += ["--local-module", f"driver:{name}={repo}"]
    ath12k = stage / "Ath12kWifi"
    clone_at("https://github.com/UniXNU/Ath12kWifi.git", ath12k, LOCK["ath12k"])
    options += ["--local-module", f"driver:Ath12kWifi={ath12k}"]
    (stage / "build-inputs.json").write_text(json.dumps({
        "unixnu": str(core / "unixnu"), "options": options, "rustflags": LOCK["rustflags"],
        "core": LOCK["core"], "uefi": LOCK["uefi"], "ath12k": str(ath12k),
    }, indent=2) + "\n")
    print(f"Prepared isolated sources: {stage / 'build-inputs.json'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, required=True, help="Read-only reference checkout")
    parser.add_argument("--uefi", type=Path, required=True, help="Local firmware repository with the pinned commit")
    parser.add_argument("--stage", type=Path, help="If provided, create this new directory and apply the recipe there")
    args = parser.parse_args()
    try:
        core, uefi = args.core.resolve(), args.uefi.resolve()
        check(core, uefi)
        if args.stage:
            prepare(core, uefi, args.stage.resolve())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
