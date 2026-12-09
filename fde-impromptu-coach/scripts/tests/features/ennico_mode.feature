Feature: Ennico slots train persuasion without pressure
  Cliff Ennico persuades by asking about the listener's world, naming a fear or
  a passion he can fix, showing the fix and the better day after, then landing
  a one-line verdict. Ennico slots make that shape a daily rep for listeners
  who can say no: frontline leads, managers, peer teams and interviewers.
  Executives and account leaders keep the headline window. The rubric lives in
  references/ennico_design.md.

  Scenario: Ennico mode stays off until the learner turns it on
    Given a fresh install
    When thirty days of sets are planned and filled from the bank
    Then no slot asks for the Ennico format
    And no Ennico question is picked

  Scenario: Ennico focus turns one slot into an Ennico slot
    Given ennico_mode.enabled is true
    When today's set is planned and written by Claude
    Then exactly 1 of 5 questions has the Ennico format
    And its listener is not an executive or account leader
    And the prompt asks Claude for format "ennico" on that slot

  Scenario: Ennico focus survives the offline fallback
    Given ennico_mode.enabled is true and Claude is unreachable
    When today's set is built from the question bank
    Then exactly 1 of 5 questions is an Ennico question from the bank

  Scenario: A question written in another shape is rejected
    Given an Ennico slot
    When Claude writes that question in another format
    Then the question is rejected with the reason
    And the slot is filled from the bank with an Ennico question

  Scenario: Ennico slides show the shape and the six checks
    Given an Ennico question at level 4
    When the deck is built
    Then the slide shows "Ennico shape: Ask → Fear or passion → Fix → After → Verdict"
    And the wrap-up cue reads "Land the verdict"
    And the speaker notes list the six Ennico checks

  Scenario: The answer key adds the Ennico answer
    Given a recorded day with an Ennico slot
    When the answer key is written
    Then that card shows the Ennico answer tagged Ask, Fear or passion, Fix, After and Verdict
    And it lists the six checks to score the take

  Scenario: An Ennico answer that skips the opening question is rejected
    Given Claude returns an Ennico answer whose first sentence is not a question
    When the answer key is validated
    Then that answer is rejected with the reason
