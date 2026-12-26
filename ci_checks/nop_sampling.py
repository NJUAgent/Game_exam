"""Harbor smoke-test hook for the built-in, immediately returning nop agent."""
import asyncio


class NopSampling:
    async def on_job_start(self, job):
        agent, = job.config.agents
        if agent.name != "nop" or agent.model_name or agent.import_path:
            raise ValueError("NopSampling is only for the built-in nop control")
        job.on_agent_ended(self.before_collection)

    async def before_collection(self, event):
        # Leave two 5-second monitor intervals before sealing the zero-action trial.
        # No model, simulator request, timer override or access to the record.
        await asyncio.sleep(10)

    async def on_job_end(self, job_result):
        pass
