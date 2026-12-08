# Incident: one bad record blocked the live feed for hours

**Type:** bug (infrastructure as code)

During a test replay, one malformed record reached Kinesis. The score Lambda
failed on it, and the whole batch was retried again and again. Every event
behind it was stuck, so the scoreboard froze for hours, until the record
expired from the stream.

Change the stack so that:
- a failing batch is retried **a limited number of times** (at most 10), not forever;
- a failing batch is **split in half** to find the bad record;
- the function can report **which record** failed, so only that one is retried
  (the Lambda code already returns `batchItemFailures`).

The fix belongs in `template.yaml` (AWS SAM). Only change the score function's
Kinesis event source. You don't need to deploy anything.
