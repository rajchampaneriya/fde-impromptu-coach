Feature: Case Drill opens with an interview classic and answers it from your own evidence
  Interviewers ask the same ten questions in every loop, and each answer reads from four
  assets: a positioning line, an index of stories, evidence of growth and a reason for the
  target company. Case Drill asks one classic on camera before each case from Monday to
  Thursday, tags Friday stories with the classics they answer, and checks how the learner
  describes themselves against the growth data. No new practice, no new streak and no
  seventh dimension.

  Scenario: A weekday case opens with one hidden classic
    Given today's case on an opener day
    When the deck is built
    Then an opener slide sits after the intro and before the cold brief and the story
    And its wording stays off the case card, the problem map, status and history until the day is recorded

  Scenario: The first opener of the week asks for the positioning answer
    Given the first opener day of a week in any phase
    When the opener is picked
    Then it is a wording of "Tell us a bit about yourself"

  Scenario: The other opener days rotate the classics by due date
    Given ratings for past openers
    When the second opener of the week is picked
    Then the classic with the earliest next-drill date comes first, from the export's spacing table

  Scenario: The receiver and the clock tighten with the phase
    Given the learner is in phase 1, 2 or 3
    When the opener slide is built
    Then the receiver is a recruiter, a hiring manager, or a VP with a Chief Architect
    And the opener runs 90, 75 or 60 seconds

  Scenario: The opener bank refuses an incomplete probe card
    Given assets/opener_bank.json
    When validate_opener_bank runs
    Then every classic has three to five wordings, a shape, a trap and the assets it reads from

  Scenario: Turning the opener off keeps the old timeline
    Given case.opener.enabled is false, and a session recorded before openers existed
    When Monday's deck is built and the old session's speaking windows are measured
    Then neither has an opener slide and the story starts right after the intro

  Scenario: Asking for a classic swaps today's opener and keeps the case
    Given today's unrecorded Monday case
    When fde-coach case generate --classic 5 runs
    Then the opener asks "Why should we hire you?" and the company is unchanged

  Scenario: A Saturday redo repeats the day's classic in a new wording
    Given the week's weakest case had an opener
    When the redo is built
    Then its opener asks the same classic in a wording not used that week

  Scenario: Friday's story answers the weaker story question
    Given a Friday and promoted stories that cover question 6 but not question 7
    When the story is generated
    Then the story slide frames the brief as "Greatest professional achievement"
    And the question back reads "Do you have any questions for us?"

  Scenario: The opener is scored blind and apart from the six dimensions
    Given a recorded session with a transcript
    When the learner scores with --self and --opener
    Then the scorecard shows the opener's score, moves, trap check and model answer only after the blind score
    And the six dimension scores, trends and phase gates are unchanged

  Scenario: An opener move needs a verbatim quote
    Given the coach marks an opener move as a hit with a quote that is not in the transcript
    When the coach JSON is validated
    Then that move is stored as missing without a retry

  Scenario: Stories build a coverage table of the classics
    Given three promoted Friday stories tagged by the coach
    When the growth report runs
    Then each of classics 1, 2, 5, 6, 7 and 9 shows its strongest story or "no story yet"

  Scenario: A weakness answer is checked against the growth data
    Given four weeks of blind-scored sessions and a strengths and weaknesses opener
    When the coach scores the opener
    Then the scorecard puts the weakness the learner named beside the top growth area and its trend
    And a mismatch reads "You named X. Your data shows Y."

  Scenario: A self answer is not checked before the data is ready
    Given fewer than four blind-scored sessions and a strengths and weaknesses opener
    When the coach checks the answer against the growth data anyway
    Then calibrated self is kept as not applicable and no self-check is stored
    And the scorecard says there are not enough blind-scored sessions yet

  Scenario: An answer that strays from the positioning line is named
    Given case.positioning is set and a why should we hire you opener
    When the coach scores the opener
    Then the scorecard says whether the answer agrees with the line

  Scenario: Openers feed the tracker's Motivation & fit rows
    Given recorded openers since a date
    When fde-coach case export runs
    Then each classic is one Questions row in Motivation & fit, merged across wordings, with the better answer headline first

  Scenario: Private names in an opener are flagged and redacted
    Given case.private_names holds an employer's name
    When an opener transcript says it
    Then the scorecard flags it and the coach sees [name]

  Scenario: A recited opener is flagged
    Given two recorded answers to the same classic
    When the second repeats more than 40% of the first's four-word phrases after its first sentence
    Then the scorecard flags self read-back

  Scenario: The case skill routes the classics
    Given the case skill
    When the learner asks to practise a classic, set a positioning line or see story coverage
    Then the skill runs fde-coach case generate --classic, fde-coach config --set or fde-coach case growth --json
