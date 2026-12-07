#!/usr/bin/env bash
set -euo pipefail

# No provider execution, network media fetch, or client runtime in this test.
client="${1:?mobile or desktop}"
work="${2:?temporary directory}"
case "$client" in
  mobile) repo=NuvioMobile; ref=4d1dbf79cc6f8288e5d60da8b88fcaa0694e91e0; parser_blob=09654918b66f9eb73a49812bd0a20e257862b569 ;;
  desktop) repo=NuvioDesktop; ref=61ffbf9fe212bd64c37b58e6b60d891076bd3d21; parser_blob=d62b4f00aa9990b1fe8993c06f3a444c3018f55e ;;
  *) exit 2 ;;
esac
bench="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$work/source" "$work/files" "$work/deps"
git init -q "$work/source"
git -C "$work/source" fetch --no-tags --no-recurse-submodules --depth=1 "https://github.com/NuvioMedia/$repo.git" "$ref"
test "$(git -C "$work/source" rev-parse FETCH_HEAD)" = "$ref"
base=composeApp/src/commonMain/kotlin/com/nuvio/app/features/streams
for name in StreamModels.kt StreamParser.kt; do
  git -C "$work/source" show "FETCH_HEAD:$base/$name" > "$work/files/$name"
done
test "$(git hash-object "$work/files/StreamModels.kt")" = e8456a1289968f03187a672730ce67f9819e3e0f
test "$(git hash-object "$work/files/StreamParser.kt")" = "$parser_blob"
# Match the version in the two upstream version catalogs.
for name in kotlinx-serialization-core-jvm kotlinx-serialization-json-jvm; do
  curl --fail --silent --show-error --max-time 60 --output "$work/deps/$name.jar" "https://repo.maven.apache.org/maven2/org/jetbrains/kotlinx/$name/1.10.0/$name-1.10.0.jar"
done
# Lock the bytes observed in both successful CI jobs 47837169380.
# This is a reproducibility pin, not independent upstream signature verification.
(
  cd "$work/deps"
  printf '%s\n' \
    '14d6f27ce28f61ebc4a516d562f911b7bc01cfbe5397fb884c45ea0db044c635  kotlinx-serialization-core-jvm.jar' \
    'af1e3e1e8ee3176468e1ec729df853b2066071de94a84c412ad9fa135cb37f3a  kotlinx-serialization-json-jvm.jar' | sha256sum --check --strict
)
cp="$work/deps/kotlinx-serialization-core-jvm.jar:$work/deps/kotlinx-serialization-json-jvm.jar"
# Explicitly disable unrelated app dependencies. Do not stub the parser or models.
cat > "$work/files/AppFeaturePolicy.kt" <<'EOF'
package com.nuvio.app.core.build
object AppFeaturePolicy { val p2pEnabled: Boolean get() = error("out of scope") }
EOF
cat > "$work/files/ServerPlaybackTarget.kt" <<'EOF'
package com.nuvio.app.features.servers
class ServerPlaybackTarget private constructor()
EOF
cat > "$work/files/UsenetRepository.kt" <<'EOF'
package com.nuvio.app.features.usenet
object UsenetRepository { val isSupported: Boolean get() = error("out of scope") }
EOF
cat > "$work/files/UnsupportedFields.kt" <<'EOF'
package com.nuvio.app.features.streams
import kotlinx.serialization.json.JsonElement
fun JsonElement?.toStreamClearKeys(): String? {
    check(this == null) { "unsupported field in controlled fixture" }
    return null
}
EOF
kotlinc -classpath "$cp" "$work/files/"*.kt "$bench/ParserControl.kt" -include-runtime -d "$work/parser.jar"
java -cp "$work/parser.jar:$cp" com.nuvio.app.features.streams.ParserControlKt "$client"
