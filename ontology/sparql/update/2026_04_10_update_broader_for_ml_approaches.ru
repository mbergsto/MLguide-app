PREFIX : <http://h-da.de/ml-ontology/>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>

INSERT DATA {
    :deep_neural_network skos:broader :artificial_neural_network .
    :variational_autoencoder skos:broader :autoencoder .
    :graph_attention_network skos:broader :graph_neural_network .
    :graph_convolutional_network skos:broader :graph_neural_network .
    :graphsage skos:broader :graph_neural_network .
    :reinforce skos:broader :policy_gradient .
    :proximal_policy_optimization skos:broader :policy_gradient .
    :actor_critic skos:broader :policy_gradient .
    :soft_actor_critic skos:broader :actor_critic .
    :deep_deterministic_policy_gradient skos:broader :actor_critic .
    :twin_delayed_deep_deterministic_policy_gradient skos:broader :deep_deterministic_policy_gradient .
    :asynchronous_advantage_actor_critic skos:broader :actor_critic .
    :deep_q_network skos:broader :q_learning .


}