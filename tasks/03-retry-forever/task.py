TITLE = "Poison record blocks the stream (SAM)"
KIND = "infra"

PLANTED = """            MaximumBatchingWindowInSeconds: 1
            MaximumRetryAttempts: -1
"""
ORIGINAL = """            MaximumBatchingWindowInSeconds: 1
            MaximumRetryAttempts: 3
            BisectBatchOnFunctionError: true
            FunctionResponseTypes:
              - ReportBatchItemFailures
"""

# Plant the bug: retry forever, no bisect, no partial batch failures.
INJECT = [("template.yaml", ORIGINAL, PLANTED)]
SOLUTION = [("template.yaml", PLANTED, ORIGINAL)]
