# ff-packages

ff 앱이 패키지 목록을 받아 가는 **배포 허브**입니다. 소스는 각 패키지 저장소에 있고, 이 저장소는 빌드된 `.jhp` 와
`index.json` 만 Releases(`packages` 태그)에 모아 둡니다.

- 앱이 읽는 주소: `https://github.com/aniclass/ff-packages/releases/download/packages/index.json`
- 모으는 곳: `sources.json` 의 저장소들 (각 저장소의 **최신 릴리스**에 `index.json` 과 `.jhp` 가 있어야 함)
- 동기화: 매시간 · 수동(Actions → 패키지 목록 동기화 → Run workflow) · `sources.json` 수정 시 · 패키지 저장소의 `repository_dispatch`(`package-released`)
- 같은 id 는 더 높은 버전만 남기며, sha256 이 맞지 않는 파일은 건너뜁니다.

## 패키지 추가
1. 패키지 저장소가 릴리스마다 `.jhp` 와 `index.json` 을 올립니다 (ff 의 `docs/REGISTRY.md` 형식, `file` 은 파일명만).
2. `sources.json` 에 `"소유자/저장소"` 를 추가합니다.
3. 소스가 **비공개**면 소스 읽기 권한 토큰을 이 저장소 Secret `PACKAGES_SOURCE_TOKEN` 에 등록합니다.
