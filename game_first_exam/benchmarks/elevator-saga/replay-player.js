/* Observer-only replay. Use the original DOM templates and world presenters. */
const challenge = challenges[replayData.challenge - 1];
const template = name => document.getElementById(`${name}-template`).innerHTML.trim();
const title = $(".challenge").html(
    `<h3>Challenge #${replayData.challenge}: ${challenge.condition.description}</h3>`
);
const episode = createEpisode(challenge, randomState, world => {
    presentWorld($(".innerworld"), world, ...["floor", "elevator", "elevatorbutton", "user"].map(template));
    presentStats($(".statscontainer"), world);
});

let position = 0;
function finishReplay() {
    const observation = episode.snapshot().observation;
    const matches = Object.entries(replayData.metrics).every(([key, value]) =>
        key === "native_completion" ? value === Number(observation.outcome === "won") : value === observation[key]
    );
    const outcome = observation.outcome === "running" ? "incomplete" : observation.outcome;
    title.append($("<strong>").text(matches ? `Replay ended: ${outcome}` : "Replay diverged"));
    document.body.dataset.replayStatus = matches ? outcome : "diverged";
}

function advanceReplay() {
    if (position >= replayData.actions.length) return false;
    episode.step(replayData.actions[position++]);
    if (position === replayData.actions.length) {
        finishReplay();
    }
    return true;
}

// Disable automatic playback for frame capture in a headless browser.
if (!replayData.actions.length) {
    finishReplay();
} else if (!new URLSearchParams(location.search).has("manual")) {
    const timer = setInterval(() => {
        if (!advanceReplay()) clearInterval(timer);
    }, 100);
}
