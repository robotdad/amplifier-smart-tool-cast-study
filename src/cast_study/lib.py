"""Top level entry point for the Cast Study library."""

from cast_study.capabilities.app import mcp_server as app_server_module
from cast_study.capabilities.app import server as app_module
from cast_study.capabilities.app.mcp_server import AppServer
from cast_study.capabilities.assemble_book.operation import assemble_book as assemble_book
from cast_study.capabilities.assemble_ensemble.operation import assemble_ensemble as assemble_ensemble
from cast_study.capabilities.assemble_performance.operation import assemble_performance as assemble_performance
from cast_study.capabilities.assemble_sheet.assemble import assemble_sheet as assemble_sheet
from cast_study.capabilities.assemble_styles.operation import assemble_styles as assemble_styles
from cast_study.capabilities.assess_continuity.operation import assess_continuity as assess_continuity
from cast_study.capabilities.check_continuity.operation import check_continuity as check_continuity
from cast_study.capabilities.design_identity.design import design_identity as design_identity
from cast_study.capabilities.develop_inner_life.operation import develop_inner_life as develop_inner_life
from cast_study.capabilities.develop_partner.operation import develop_partner as develop_partner
from cast_study.capabilities.direct_ensemble.operation import direct_ensemble as direct_ensemble
from cast_study.capabilities.direct_performance.operation import direct_performance as direct_performance
from cast_study.capabilities.inspect_ensemble.operation import inspect_ensemble as inspect_ensemble
from cast_study.capabilities.inspect_performance.operation import inspect_performance as inspect_performance
from cast_study.capabilities.inspect_sheet.inspect import inspect_sheet as inspect_sheet
from cast_study.capabilities.intelligence_models import intelligence_models
from cast_study.capabilities.plan_cast.operation import plan_cast as plan_cast
from cast_study.capabilities.revise_study.revise import revise_study as revise_study
from cast_study.capabilities.translate_style.operation import translate_style as translate_style
from cast_study.core import manifest
from cast_study.core import skill as skill_module
from cast_study.schemas import IntelligenceModels, Manifest


def app_server() -> AppServer:
    """The app's MCP server: the tool that opens the app, the tool its view calls, and the view as an MCP App.

    Serve `AppServer.server` over any MCP transport. `AppServer.open` serves the browser host page, which renders the
    view for agents that cannot embed it and reaches the same server at its own `/mcp`.
    """
    return app_server_module.AppServer(skill_module.DISTRIBUTION, version)


def app_view() -> str:
    """The app's view, an MCP App: the HTML a host renders inline, and the one the browser host page renders."""
    return app_module.view()


def list_intelligence_models() -> IntelligenceModels:
    """The models of the installed agent providers, each with its reasoning efforts, and what runs when given none."""
    return intelligence_models.list_intelligence_models()


def load_manifest() -> Manifest:
    """The tool's manifest as structured data, read from the SMART_TOOL.md shipped inside the package."""
    return manifest.load_manifest()


def skill(capability: str | None = None) -> str:
    """The tool's skill, or the named capability's own skill, wrapped so a reader knows where the tool's files are."""
    return skill_module.skill(capability)


def version() -> str:
    """The installed package's version, from its metadata."""
    return skill_module.version()
