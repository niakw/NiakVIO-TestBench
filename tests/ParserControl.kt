package com.nuvio.app.features.streams

// Parser/model qualification only; never opens the URLs.
fun main(args: Array<String>) {
    check(args.size == 1 && args[0] in listOf("mobile", "desktop"))
    val mobile = args[0] == "mobile"
    val checks = linkedMapOf<String, Boolean>()
    fun parse(body: String) = StreamParser.parse(body, "Local fixture", "fixture")
    val stream = parse("""{"streams":[{"url":"http://127.0.0.1:8080/control.mp4","name":"Fixture","title":"Synthetic title","type":" MOVIE ","behaviorHints":{"filename":"control.mp4","videoSize":12345,"proxyHeaders":{"request":{"X-Fixture":"local"}}},"subtitles":[{"url":"http://127.0.0.1:8080/one.vtt","lang":" fra ","label":" French "},{"url":"http://127.0.0.1:8080/two.vtt","language":"eng","name":"English"},{"url":"http://127.0.0.1:8080/three.vtt","label":"Unknown"},{"url":" "},{"url":42},null]}]}""").single()
    checks["direct_url"] = stream.url == "http://127.0.0.1:8080/control.mp4"
    checks["title"] = stream.name == "Fixture" && stream.title == "Synthetic title"
    checks["description_fallback"] = stream.description == stream.title
    checks["type_normalization"] = stream.streamType == "movie"
    checks["source_identity"] = stream.addonId == "fixture" && stream.addonName == "Local fixture"
    checks["fixture_headers"] = stream.behaviorHints.proxyHeaders?.request == mapOf("X-Fixture" to "local")
    checks["filename_and_size"] = stream.behaviorHints.filename == "control.mp4" && stream.behaviorHints.videoSize == 12345L
    checks["missing_source_rejected"] = parse("""{"streams":[{"name":"No source"},null]}""").isEmpty()
    checks["empty_list"] = parse("""{"streams":[]}""").isEmpty()
    checks["missing_subtitles_empty"] = parse("""{"streams":[{"url":"http://127.0.0.1:8080/control.mp4"}]}""").single().externalSubtitles.isEmpty()
    checks["subtitle_projection_as_observed"] = stream.externalSubtitles.size == if (mobile) 3 else 0
    checks["subtitle_fields_as_observed"] = if (mobile) {
        stream.externalSubtitles.map { Triple(it.url, it.language, it.name) } == listOf(
            Triple("http://127.0.0.1:8080/one.vtt", "fra", "French"),
            Triple("http://127.0.0.1:8080/two.vtt", "eng", "English"),
            Triple("http://127.0.0.1:8080/three.vtt", "und", "Unknown"))
    } else stream.externalSubtitles.isEmpty()
    // Observe malformed input handling separately from successful media identity.
    val blank = parse("""{"streams":[{"url":"   "}]}""")
    checks["blank_url_not_direct_playable"] = blank.size == 1 && blank.single().playableDirectUrl == null
    val absent = parse("""{"streams":[{"url":null,"name":"Metadata only"}]}""")
    checks["null_url_without_source_rejected"] = absent.isEmpty()
    val malformed = runCatching { parse("""{"streams":[{"url":{}},{"url":"http://127.0.0.1:8080/control.mp4"}]}""") }
    checks["malformed_url_parse_failure_as_observed"] = malformed.isFailure
    val subtitleShape = parse("""{"streams":[{"url":"http://127.0.0.1:8080/control.mp4","subtitles":{}}]}""").single()
    checks["nonarray_subtitle_ignored"] = subtitleShape.externalSubtitles.isEmpty()
    println("""{"scope":"isolated_official_parser_with_disabled_unrelated_dependencies","client":"${args[0]}","checks":{${checks.entries.joinToString(",") { "\""+it.key+"\":"+it.value }}},"passed":${checks.values.count { it }},"total":${checks.size},"subtitleCount":${stream.externalSubtitles.size},"nativeClientTested":false,"productionRepairs":0,"publicationAuthority":false}""")
    check(checks.values.all { it })
}
