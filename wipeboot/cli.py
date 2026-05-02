"""wipeboot command-line interface."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.logging import RichHandler
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    TextColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)
from rich.table import Table

from wipeboot import __version__
from wipeboot.config import BuildConfig

console = Console()


def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(console=console, rich_tracebacks=True, markup=False)],
    )


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, prog_name="wipeboot")
@click.option("-v", "--verbose", is_flag=True, help="Enable debug logging.")
@click.pass_context
def main(ctx: click.Context, verbose: bool) -> None:
    """wipeboot — build a bootable USB that securely erases storage."""
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    _setup_logging(verbose)


@main.command()
@click.option(
    "-o", "--output",
    type=click.Path(dir_okay=False, path_type=Path),
    default=Path("dist/wipeboot.iso"),
    show_default=True,
    help="Output ISO path.",
)
@click.option(
    "--work-dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=Path("build/work"),
    show_default=True,
    help="Scratch directory (will be wiped).",
)
@click.option("--keep-work", is_flag=True, help="Don't remove the work dir after build.")
def build(output: Path, work_dir: Path, keep_work: bool) -> None:
    """Build the bootable ISO."""
    from wipeboot.iso import build as build_iso

    cfg = BuildConfig(work_dir=work_dir, output_iso=output, keep_work=keep_work)

    with Progress(
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        DownloadColumn(),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("downloading...", total=None)

        def cb(done: int, total: int) -> None:
            progress.update(task, completed=done, total=total or None)

        try:
            build_iso(cfg, progress_cb=cb)
        except Exception as exc:  # noqa: BLE001
            console.print(f"[red]build failed:[/red] {exc}")
            sys.exit(1)

    console.print(f"[green]✓ wrote {output}[/green]")


@main.command("list-usb")
def list_usb_cmd() -> None:
    """List candidate USB drives."""
    from wipeboot.usb import list_usb

    devices = list_usb()
    if not devices:
        console.print("[yellow]no removable USB devices found[/yellow]")
        return
    table = Table(title="USB devices")
    table.add_column("Path", style="cyan")
    table.add_column("Model")
    table.add_column("Size", justify="right")
    table.add_column("Bus", style="dim")
    for d in devices:
        table.add_row(d.path, d.model, d.size_human, d.bus)
    console.print(table)


@main.command()
@click.argument("device", type=str)
@click.option(
    "--iso",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    default=Path("dist/wipeboot.iso"),
    show_default=True,
)
@click.option("-y", "--yes", is_flag=True, help="Skip confirmation prompt (DANGEROUS).")
def write(device: str, iso: Path, yes: bool) -> None:
    """Write the ISO to a USB device.

    DEVICE is /dev/sdX on Linux or \\\\.\\PhysicalDriveN on Windows.
    """
    from wipeboot.usb import (
        NotARemovableUsb,
        assert_safe_target,
        confirm_typed,
        write_iso,
    )

    try:
        dev = assert_safe_target(device)
    except NotARemovableUsb as exc:
        console.print(f"[red]✗ {exc}[/red]")
        sys.exit(2)

    console.print(
        f"[yellow]about to overwrite[/yellow] {dev.path} "
        f"([bold]{dev.model}[/bold], {dev.size_human})"
    )
    if not yes and not confirm_typed("ERASE-USB"):
        console.print("[red]aborted[/red]")
        sys.exit(1)

    with Progress(
        TextColumn("[bold blue]writing"),
        BarColumn(),
        DownloadColumn(),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("write", total=iso.stat().st_size)

        def cb(done: int, total: int) -> None:
            progress.update(task, completed=done, total=total)

        write_iso(iso, device, progress_cb=cb)

    console.print(f"[green]✓ wrote {iso} -> {device}[/green]")


@main.command()
@click.argument("iso", type=click.Path(exists=True, dir_okay=False, path_type=Path))
def verify(iso: Path) -> None:
    """Print the SHA256 of an ISO."""
    from wipeboot.alpine import sha256_of_file

    digest = sha256_of_file(iso)
    console.print(f"{digest}  {iso}")


if __name__ == "__main__":
    main()
