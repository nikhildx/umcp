"""MCP Prompts handler."""

from pathlib import Path
from typing import Any, Optional

from umcp.core.models import AuthContext, PromptRequest, PromptResponse
from umcp.security.audit import AuditLogger
from umcp.utils.errors import ValidationError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class PromptsHandler:
    """Handles MCP prompt templates."""

    def __init__(
        self,
        prompts_dir: Path,
        audit_logger: AuditLogger,
    ) -> None:
        """Initialize prompts handler.

        Args:
            prompts_dir: Directory containing prompt templates
            audit_logger: Audit logger
        """
        self.prompts_dir = prompts_dir
        self.audit = audit_logger

        # Ensure prompts directory exists
        self.prompts_dir.mkdir(parents=True, exist_ok=True)

    async def get_prompt(
        self,
        request: PromptRequest,
        auth_context: Optional[AuthContext] = None,
    ) -> PromptResponse:
        """Get a prompt template.

        Args:
            request: Prompt request
            auth_context: Authentication context

        Returns:
            Prompt response
        """
        request_id = request.request_id or "unknown"

        try:
            # Load prompt template
            prompt_file = self.prompts_dir / f"{request.prompt_name}.md"

            if not prompt_file.exists():
                raise ValidationError(f"Prompt not found: {request.prompt_name}")

            # Read template
            with open(prompt_file, "r") as f:
                template = f.read()

            # Substitute parameters
            prompt = self._substitute_parameters(template, request.parameters)

            # Audit log
            self.audit.log_prompt_access(
                request_id=request_id,
                auth_context=auth_context,
                prompt_name=request.prompt_name,
                parameters=request.parameters,
                result="success",
            )

            return PromptResponse(
                success=True,
                prompt=prompt,
                request_id=request_id,
            )

        except Exception as e:
            # Audit log
            self.audit.log_prompt_access(
                request_id=request_id,
                auth_context=auth_context,
                prompt_name=request.prompt_name,
                parameters=request.parameters,
                result="failure",
                error=str(e),
            )

            return PromptResponse(
                success=False,
                error=str(e),
                request_id=request_id,
            )

    def _substitute_parameters(
        self,
        template: str,
        parameters: dict[str, Any],
    ) -> str:
        """Substitute parameters in template.

        Args:
            template: Prompt template
            parameters: Parameters to substitute

        Returns:
            Prompt with substituted parameters
        """
        result = template
        for key, value in parameters.items():
            placeholder = f"{{{key}}}"
            result = result.replace(placeholder, str(value))
        return result

    def list_prompts(self) -> list[dict[str, Any]]:
        """List available prompts.

        Returns:
            List of prompt metadata
        """
        prompts = []

        # Scan prompts directory
        if self.prompts_dir.exists():
            for prompt_file in self.prompts_dir.glob("*.md"):
                prompts.append({
                    "name": prompt_file.stem,
                    "description": self._extract_description(prompt_file),
                })

        # Add built-in prompts if files don't exist
        built_in_prompts = [
            {
                "name": "diagnose_system",
                "description": "System health diagnostics workflow",
            },
            {
                "name": "deploy_application",
                "description": "Application deployment workflow",
            },
            {
                "name": "troubleshoot_network",
                "description": "Network troubleshooting guide",
            },
            {
                "name": "manage_logs",
                "description": "Log management workflow",
            },
            {
                "name": "security_audit",
                "description": "Security audit checklist",
            },
        ]

        # Add built-in prompts that don't exist as files
        existing_names = {p["name"] for p in prompts}
        for built_in in built_in_prompts:
            if built_in["name"] not in existing_names:
                prompts.append(built_in)

        return prompts

    def _extract_description(self, prompt_file: Path) -> str:
        """Extract description from prompt file.

        Args:
            prompt_file: Path to prompt file

        Returns:
            Description (first line or filename)
        """
        try:
            with open(prompt_file, "r") as f:
                first_line = f.readline().strip()
                # Remove markdown header if present
                if first_line.startswith("#"):
                    return first_line.lstrip("#").strip()
                return first_line or prompt_file.stem
        except Exception:
            return prompt_file.stem
