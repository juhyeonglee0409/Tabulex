# 연구와 배포를 기록하는 방법

이 저장소는 [Tabulex](https://github.com/juhyeonglee0409/Tabulex)의 확장형을 쓴다. 결정만으로는 알 수 없는 두 가지에 답한다. 이 결정은 무엇을 근거로 했나, 그리고 실제로 반영됐나. 결정을 적는 방법은 그대로 [README.md](README.md)에 있다.

평소에 읽는 것은 달라지지 않는다. 시작할 때는 `CURRENT.md`와 `STATUS.md`만 읽는다. 연구와 배포 기록은 작업에 필요할 때만 연다.

| 기록 | 담는 내용 | 위치 |
| --- | --- | --- |
| 결정 | 무엇을 할지 | `docs/decisions/DL_...` |
| 연구 | 무엇을 시험했고 결과가 어땠는지 | `docs/research/RS_...` |
| 배포 | 무엇이 나갔고 어떤 결정이 담겼는지 | `docs/releases/RL_...` |

ID는 결정과 같은 모양이다. `RS_주제_YYYYMMDD_번호`로 쓴다. 이 폴더에 있는 다른 파일은 도구가 건드리지 않는다.

## 연구

결과를 근거로 결정할 일이 있을 때 적는다. 잠깐 살펴본 일은 적지 않아도 된다.

1. **결과를 보기 전에 계획부터 커밋한다.** 상태를 `planned`로 하고, 무엇이 나오면 답이 되는지 `expect`에 적는다. 누가 봐도 판정할 수 있게 쓴다.
2. 시험한다. 상태를 `done`으로 바꾸고, `expect`의 각 줄을 `findings`에 그대로 옮긴 뒤 앞에 판정을 하나씩 붙인다. `holds-for`는 계획대로 둔다. 실제로 더 좁은 범위만 시험했을 때만 좁힌다.
3. 그 결과로 무엇을 할지 결정으로 적고, `depends-on`에 이 연구를 적는다. 아무것도 바꾸지 않기로 했어도 적는다.

```markdown
---
id: RS_PRINT_SIZE_20260501_001
status: done
date: 2026-05-01
by: Claude
holds-for: "최근 5년 안에 나온 휴대폰으로 찍은 사진"
expect:
  - "10명 중 8명 이상이 A4 인화를 선명하다고 한다."
  - "잘라 낸 사진도 A4에서 선명하다."
findings:
  - supported: "10명 중 8명 이상이 A4 인화를 선명하다고 한다."
  - not measured: "잘라 낸 사진도 A4에서 선명하다."
  - observed: "밤에 찍은 사진은 어떤 크기에서도 거칠어 보인다."
evidence:
  - "답변지 10장, 동호회 서류철에 보관"
---

# 휴대폰 사진을 A4로 뽑아도 선명한가?

회원 10명이 같은 인화 12장을 봤다. 9명이 선명하다고 했다. 잘라 낸 사진은 아무도 가져오지 않았다.
```

| 판정 | 언제 쓰나 |
| --- | --- |
| `supported` | `expect`에 적은 대로 됐을 때 |
| `failed` | 그대로 되지 않았을 때 |
| `unclear` | 결과로 판단할 수 없을 때 |
| `invalid` | 시험 자체가 잘못돼서 답을 낼 수 없을 때 |
| `not measured` | 재지 못했을 때. 그 줄을 빼지 않는다 |
| `observed` | 하다가 알게 된 것. 계획 없이 살펴봤다면 모두 이것으로 적는다 |

- **연구는 사실을 적는다. 규칙이 아니다.** `failed`여도 사용자가 정하기 전에는 아무것도 금지하지 않는다.
- **`expect`는 나중에 쓰지 않는다.** 결과를 먼저 봤다면 `expect`를 빼고 `observed`로 적는다.
- **`evidence`에는 결과 원본이 어디 있는지 적는다.** 저장소 안의 경로를 쓰거나, 어디에 보관했는지 말로 적는다. 비밀 정보와 개인정보는 저장소에 넣지 않는다.
- 끝난 연구가 틀렸다고 밝혀지면 `invalid`로 바꾸고 `## 무효 이유`를 적는다. `findings`는 그대로 둔다. 그러면 다시 볼 결정을 `check`가 알려 준다. 새 연구가 나오면 그 연구의 `supersedes`에 옛 ID를 적고, 옛 상태를 `superseded by <새 ID>`로 바꾼다.
- 끝나기 전에 그만두면 `stopped`로 바꾸고 `## 중단 이유`를 적는다.

## 배포

무언가를 내보내고, 그곳에서 돌아가는 것을 확인한 다음 적는다.

```markdown
---
id: RL_ORDER_PAGE_20260510_001
status: released
date: 2026-05-10
by: Claude
version: "4f1c2ab"
where: "동호회 웹사이트"
carries-out:
  - DL_PRINT_SIZE_20260502_007
checks:
  테스트: passed
  휴대폰에서 주문하기: not run
---

# 주문 페이지

버전은 실제 페이지에서 읽었다.
```

- **`version`은 실제로 돌아가는 곳에서 옮겨 적는다.** 보내려고 했던 버전을 적지 않는다.
- **하지 않은 확인도 적는다.** `passed`, `failed`, `not run`(안 함) 중에서 고르고, 알 수 없으면 `not recorded`로 적는다. 통과하는 것을 직접 보지 않았으면 `passed`라고 적지 않는다. `not run`은 나중에 채워도 된다.
- **"확정"은 정했다는 뜻이지 반영됐다는 뜻이 아니다.** 배포해야 효과가 있는 결정에는 `needs-release: yes`를 적는다. 배포에 담길 때까지 `check`가 알려 준다.
- 배포를 되돌리면 `rolled back`으로 바꾸고 `## 되돌린 이유`를 적는다. 다음 버전은 새 기록으로 적는다.

## 정말 끝났나

목표 하나에 여러 가지가 필요하면, 그 목표를 정한 결정이나 연구에 필요한 주제를 적는다.

```markdown
---
id: DL_PRINT_SIZE_20260502_007
status: accepted
date: 2026-05-02
decision-makers: 사용자
area: 결과물
scope: "회원이 주문하는 인화"
rule:
  - "A4로 인화한다."
depends-on:
  - RS_PRINT_SIZE_20260501_001
needs-release: yes
done-when:
  - RL_ORDER_PAGE
---

# 인화 크기

## Context and Problem Statement

시험에서 A4로도 충분히 선명했다.

확정 원문: "A4로 하자. 주문 페이지에 올려 줘."
```

배포는 `carries-out`에 그 결정이 적혀 있어야 인정된다. 목표를 연구에 적었다면 그 연구를 근거로 한 결정이 적혀 있어야 한다.

사용자에게 끝났다고 말하기 전에 `done`을 실행한다. 빠진 것과 확인하지 않은 것이 나온다.

```text
$ python3 scripts/tabulex.py done DL_PRINT_SIZE_20260502_007
NOTE   RL_ORDER_PAGE_20260510_001: check not run: 휴대폰에서 주문하기
NOTE   인화 크기: nothing is missing from what the records name
done: 0 blocked, 0 warnings
```

둘 다 사용자에게 알린다. 아무도 목록에 적지 않은 것은 도구도 모른다.

## 연구가 틀렸다면

`impact`는 연구에서 시작해 이미 반영된 것까지 보여 준다.

```text
$ python3 scripts/tabulex.py impact RS_PRINT_SIZE_20260501_001
휴대폰 사진을 A4로 뽑아도 선명한가? (RS_PRINT_SIZE_20260501_001)
  인화 크기 (DL_PRINT_SIZE_20260502_007)
    주문 페이지 (RL_ORDER_PAGE_20260510_001, released)
NOTE   to review if it changes: 1 that rest on it directly, 1 through another
impact: 0 blocked, 0 warnings
```

## `check`가 보는 것

| 막는 것 | 알려 주는 것 |
| --- | --- |
| 끝난 연구에 결과나 근거가 없거나, `expect`의 한 줄에 판정이 없거나 둘임 | 계획이 앞선 커밋에 없거나 계획과 달라진 결과 |
| `expect`에 없던 것을 `supported`나 `failed`로 적음 | 결과가 없거나, 무효이거나, 대체된 연구를 근거로 한 결정 |
| 끝난 연구나 배포 기록을 고치거나 지움 | 확인에 실패했는데 나간 배포, 사용자가 확정하지 않은 결정이 담긴 배포 |
| 이유 없이 그만두거나, 무효로 하거나, 되돌림 | 결과를 기다리는 연구, 어떤 기록도 근거로 삼지 않은 연구 |
| | 지웠거나 새 기록에 옮기지 않은 연결과 목표 |
| 없는 기록을 가리키는 연결 | 아직 배포에 담기지 않은 결정, 끝나지 않은 목표 |

- 계획을 적은 커밋을 남기려면 커밋을 하나로 뭉치지 않고(squash 없이) 합친다.
- Git은 어느 파일이 먼저 올라왔는지 보여 준다. 그때 이미 결과를 봤는지는 알 수 없다.
- 도구는 실제로 무엇이 돌아가는지 모른다. 배포 기록에 적힌 것을 보여 줄 뿐이다.
