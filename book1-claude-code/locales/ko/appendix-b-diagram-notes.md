# 부록 B Diagram: runtime 골격 그리기

앞의 여러 장에서는 runtime 구조를 글로 설명했다. 글만으로도 이해할 수 있지만, 어떤 구조는 그림으로 보면 더 분명해진다. Claude Code는 "prompt 뭉치에 tool 몇 개를 붙인 것"이 아니라 상당히 명확한 state machine system이다.

## B.1 Diagram 1: Claude Code 전체 control plane

![Claude Code 전체 control plane](diagrams/diag-01-claude-code-control-plane-ko.png)

이 그림을 "사용자 -> model -> tool -> 출력" 같은 단순한 흐름도로 그리면 실제로 중요한 기관이 모두 가려진다. Claude Code를 다음 다섯 계층으로 나누어 보는 편이 더 정확하다.

1. 사용자 interaction 계층
2. control plane 계층
3. execution loop 계층
4. 외부 capability 계층
5. persistence와 observability 계층

그림의 핵심은 모든 module을 빠짐없이 나열하는 것이 아니라 다음 세 가지를 강조하는 데 있다.

- model은 가장 위에도, 가장 아래에도 있지 않다
- model은 query loop 안의 한 단계일 뿐이다
- system 전체를 묶는 것은 control plane과 recovery plane이다

## B.2 Diagram 2: Query Loop main loop와 recovery branch

![Query Loop main loop](diagrams/diag-b02-01-query-loop-main-ko.png)

![Query Loop recovery branch](diagrams/diag-b02-02-query-loop-recovery-branches-ko.png)

## B.3 Diagram 3: Tool Batch Ordering과 StreamingToolExecutor

![Tool Batch Ordering](diagrams/diag-b03-01-tool-batch-ordering-ko.png)

![StreamingToolExecutor lifecycle](diagrams/diag-b03-02-streaming-tool-executor-ko.png)

## B.4 Diagram 4: Context source와 compact rebuild

![Context source와 budget](diagrams/diag-b04-01-context-sources-and-budget-ko.png)

![Compact rebuild pipeline](diagrams/diag-b04-02-compact-rebuild-pipeline-ko.png)

## B.5 Diagram 5: Coordinator-worker flow와 verification 분리

![Coordinator와 worker flow](diagrams/diag-b05-01-coordinator-worker-flow-ko.png)

![Verification 분리](diagrams/diag-b05-02-verification-separation-ko.png)

## B.6 Diagram 6: 팀 governance map

![팀 governance map](diagrams/diag-06-team-governance-map-ko.png)
