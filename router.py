import asyncio
from prefect.client.orchestration import get_client
from prefect.exceptions import ObjectNotFound

async def cancel_orphaned_scheduled_flow_runs():
    async with get_client() as client:
        # List all scheduled flow runs
        flow_runs = await client.read_flow_runs(
            limit=1000,
            flow_run_filter={
                "state": {"type": {"any_": ["SCHEDULED"]}}
            }
        )

        for flow_run in flow_runs:
            try:
                # Try to fetch the deployment
                await client.read_deployment(flow_run.deployment_id)
            except ObjectNotFound:
                # Deployment doesn't exist => cancel this flow run
                print(f"Cancelling orphaned run: {flow_run.name} ({flow_run.id})")
                await client.set_flow_run_state(
                    flow_run_id=flow_run.id,
                    state={"type": "Cancelled", "name": "Cancelled by cleanup"}
                )

if __name__ == "__main__":
    asyncio.run(cancel_orphaned_scheduled_flow_runs())
