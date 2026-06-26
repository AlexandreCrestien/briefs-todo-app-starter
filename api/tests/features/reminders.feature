Feature: Système de rappels sur les todos

  Scenario: Créer un todo avec une deadline
    Given la base de données est vide
    When je crée un todo avec le titre "Rapport hebdo" et la deadline "2026-07-04T18:00:00Z"
    Then le todo retourné contient une deadline non nulle
    And le champ recurrence vaut "none"

  Scenario: La récurrence sans deadline est refusée
    Given la base de données est vide
    When je tente de créer un todo avec recurrence "weekly" et sans deadline
    Then la réponse est 422

  Scenario: Compléter un todo récurrent quotidien crée la prochaine occurrence
    Given la base de données est vide
    And il existe un todo récurrent "Standup quotidien" avec deadline "2026-07-01T09:00:00Z" et recurrence "daily"
    When je complète ce todo
    Then la liste contient 2 todos avec le titre "Standup quotidien"
    And un todo est complété et l'autre a une deadline au "2026-07-02"

  Scenario: Compléter un todo sans récurrence ne duplique pas
    Given la base de données est vide
    And il existe un todo "One-shot" sans récurrence
    When je complète ce todo
    Then la liste contient 1 todos avec le titre "One-shot"
