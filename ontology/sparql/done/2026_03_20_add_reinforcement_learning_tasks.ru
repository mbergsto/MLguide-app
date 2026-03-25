PREFIX : <http://h-da.de/ml-ontology/>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

INSERT DATA {
  :reinforcement_learning_family a :ML_task_family ;
      skos:prefLabel "reinforcement learning" ;
      rdfs:comment "Family of ML tasks: reinforcement learning." .

  :policy_learning a :ML_task ;
      skos:prefLabel "policy learning" ;
      :belongs_to :reinforcement_learning ;
      :has_family :reinforcement_learning_family ;
      rdfs:comment "Reinforcement learning task focused on learning a policy that maps states to actions." .

  :value_estimation a :ML_task ;
      skos:prefLabel "value estimation" ;
      :belongs_to :reinforcement_learning ;
      :has_family :reinforcement_learning_family ;
      rdfs:comment "Reinforcement learning task focused on estimating value functions such as state values or action values." .

  :policy_optimization a :ML_task ;
      skos:prefLabel "policy optimization" ;
      :belongs_to :reinforcement_learning ;
      :has_family :reinforcement_learning_family ;
      rdfs:comment "Reinforcement learning task focused on directly optimizing a policy to maximize expected return." .

  :reinforce :used_for :policy_learning, :policy_optimization .
  :policy_gradient :used_for :policy_learning, :policy_optimization .
  :proximal_policy_optimization :used_for :policy_learning, :policy_optimization .
  :deep_deterministic_policy_gradient :used_for :policy_learning, :value_estimation, :policy_optimization .
  :twin_delayed_deep_deterministic_policy_gradient :used_for :policy_learning, :value_estimation, :policy_optimization .
  :actor_critic :used_for :policy_learning, :value_estimation, :policy_optimization .
  :soft_actor_critic :used_for :policy_learning, :value_estimation, :policy_optimization .
  :asynchronous_advantage_actor_critic :used_for :policy_learning, :value_estimation, :policy_optimization .
  :deep_reinforcement_learning :used_for :policy_learning, :value_estimation, :policy_optimization .
  :q_learning :used_for :value_estimation .
  :deep_q_network :used_for :value_estimation .
  :deep_neural_network :used_for :policy_learning, :value_estimation .
  :multi_layer_perceptron :used_for :policy_learning, :value_estimation .
  :recurrent_neural_network :used_for :policy_learning, :value_estimation .
  :transformers :used_for :policy_learning .
  :long_short_term_memory :used_for :policy_learning, :value_estimation .
  :gated_recurrent_unit :used_for :policy_learning, :value_estimation .
  :genetic_algorithm :used_for :policy_optimization .
  :evolutionary_strategy :used_for :policy_optimization .
  :particle_swarm_optimization :used_for :policy_optimization .
  :simulated_annealing :used_for :policy_optimization .
}
