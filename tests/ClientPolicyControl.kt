package com.nuvio.tv.ui.screens.player

import com.nuvio.tv.ui.screens.player.PlayerStartupPlaybackPolicy as Startup

fun main() {
    var checked = 0
    var syntheticFirstFrameTransitions = 0
    var pausedSyntheticFirstFrameTransitions = 0
    val flags = listOf(false, true)
    for (firstReady in flags) for (rendered in flags) for (manualPause in flags)
        for (startPaused in flags) for (tunneled in flags) {
            val state = Startup.ReadyState(firstReady, rendered, manualPause, startPaused, tunneled)
            val transition = Startup.onStateReady(state)
            val paused = manualPause || startPaused
            val expected = when {
                firstReady && tunneled -> Startup.ReadyAction.TunneledFirstReady(!paused, !paused)
                paused -> Startup.ReadyAction.None
                firstReady -> Startup.ReadyAction.ColdStartPrime(true, false)
                rendered -> Startup.ReadyAction.PostFirstFrameResume(true)
                else -> Startup.ReadyAction.PreFirstFrameResume(true, true)
            }
            check(transition.action == expected) { "action mismatch: $state" }
            check(!transition.nextState.shouldEnforceAutoplayOnFirstReady)
            check(transition.nextState.hasRenderedFirstFrame == (rendered || firstReady && tunneled))
            check(transition.nextState.userPausedManually == manualPause)
            check(transition.nextState.startPaused == startPaused)
            check(transition.nextState.isTunneledPlayback == tunneled)
            if (!rendered && transition.nextState.hasRenderedFirstFrame) {
                syntheticFirstFrameTransitions++
                if (paused) pausedSyntheticFirstFrameTransitions++
            }
            checked++
        }
    check(checked == 32 && syntheticFirstFrameTransitions == 4 && pausedSyntheticFirstFrameTransitions == 3)

    var live = 0
    for ((type, expected) in listOf("movie" to false, "series" to false, "tv" to false,
                                    "channel" to true, "CHANNEL" to true, null to false)) {
        check(LivePlaybackUiPolicy.isLivePlayback(false, type) == expected)
        live++
    }
    check(LivePlaybackUiPolicy.isLivePlayback(true, "movie")); live++
    check(LivePlaybackUiPolicy.isLivePlayback(false, "movie", true)); live++

    var growth = 0
    var duration = LivePlaybackUiPolicy.DurationGrowth()
    fun observe(key: String, ms: Long, requested: Boolean) {
        duration = LivePlaybackUiPolicy.nextDurationGrowth(duration, key, ms, requested)
    }
    observe("fixture-A", 100_000, false)
    check(duration.firstDurationMs == 0L && !duration.grew); growth++
    observe("fixture-A", 35_000, true)
    check(duration.firstDurationMs == 35_000L && !duration.grew); growth++
    observe("fixture-A", 35_500, true)
    check(!duration.grew); growth++
    observe("fixture-A", 45_000, true)
    check(!duration.grew); growth++
    observe("fixture-A", 45_001, true)
    check(duration.grew); growth++
    observe("fixture-B", 30_000, false)
    check(duration.firstDurationMs == 0L && !duration.grew); growth++
    observe("fixture-B", 35_000, true)
    check(duration.firstDurationMs == 35_000L && !duration.grew); growth++

    val clock = LivePlaybackWatchClock()
    var watch = 0
    for ((playing, now, expected) in listOf(Triple(true, 1000L, 0L), Triple(true, 6000L, 5000L),
        Triple(false, 6000L, 5000L), Triple(false, 26000L, 5000L),
        Triple(true, 26000L, 5000L), Triple(true, 31000L, 10000L))) {
        check(clock.watchedDurationMs(true, playing, now) == expected); watch++
    }
    check(clock.watchedDurationMs(false, false, 32000) == 0L); watch++
    check(clock.watchedDurationMs(true, true, 33000) == 0L); watch++
    println("""{"startupStates":$checked,"internalFirstFrameTransitionsWithoutInputFrame":$syntheticFirstFrameTransitions,"pausedInternalFirstFrameTransitionsWithoutInputFrame":$pausedSyntheticFirstFrameTransitions,"liveClassificationChecks":$live,"durationGrowthChecks":$growth,"watchClockChecks":$watch,"total":${checked+live+growth+watch},"nativeClientTested":false,"productionRepairs":0}""")
}
