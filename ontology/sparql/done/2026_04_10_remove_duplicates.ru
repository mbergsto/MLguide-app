PREFIX : <http://h-da.de/ml-ontology/>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>

# Draft cleanup for duplicate approach concepts that were introduced later in
# ml-ontology-missing-methods-ml_approach.ttl, where the canonical concept
# already exists in ml_ontology.ttl.
#
# Strategy:
# 1. Move outgoing triples from the duplicate concept to the canonical concept.
# 2. Convert the duplicate's prefLabel to an altLabel on the canonical concept.
# 3. Rewire incoming triples to point at the canonical concept.
#
# Intentionally excluded from this draft because they are not clear duplicates:
# - :extra_trees vs :extra_tree
# - :seasonal_autoregressive_integrated_moving_average vs
#   :seasonal_autoregressive_integrated_moving_average_exogenous
# - :gradient_boosting vs :gradient_boosting_tree

# Move outgoing triples to the canonical concept. prefLabel is handled separately
# below so the canonical resource does not end up with multiple prefLabels.
DELETE {
    ?duplicate ?p ?o .
}
INSERT {
    ?canonical ?p ?o .
}
WHERE {
    VALUES (?duplicate ?canonical) {
        (:multi_layer_perceptron :multilayer_perceptron)
        (:k_nearest_neighbors :k_nearest_neighbor)
        (:recurrent_neural_network :recurrent_nn)
        (:residual_network :residual_neural_network)
        (:transformers :transformer)
        (:lightgbm :light_gradient_boosting_machine)
        (:matrix_profile :martrix_profile)
        (:mean_shift :mean_shift_clustering)
    }

    ?duplicate ?p ?o .
    FILTER (?p != skos:prefLabel)
};

# Preserve the duplicate label as an alternate label on the canonical concept.
INSERT {
    ?canonical skos:altLabel ?duplicateLabel .
}
WHERE {
    VALUES (?duplicate ?canonical) {
        (:multi_layer_perceptron :multilayer_perceptron)
        (:k_nearest_neighbors :k_nearest_neighbor)
        (:recurrent_neural_network :recurrent_nn)
        (:residual_network :residual_neural_network)
        (:transformers :transformer)
        (:lightgbm :light_gradient_boosting_machine)
        (:matrix_profile :martrix_profile)
        (:mean_shift :mean_shift_clustering)
    }

    ?duplicate skos:prefLabel ?duplicateLabel .
    FILTER NOT EXISTS {
        ?canonical skos:prefLabel ?duplicateLabel .
    }
    FILTER NOT EXISTS {
        ?canonical skos:altLabel ?duplicateLabel .
    }
};

# Remove the duplicate prefLabel after it has been copied, or if it was already
# present on the canonical concept.
DELETE {
    ?duplicate skos:prefLabel ?duplicateLabel .
}
WHERE {
    VALUES (?duplicate ?canonical) {
        (:multi_layer_perceptron :multilayer_perceptron)
        (:k_nearest_neighbors :k_nearest_neighbor)
        (:recurrent_neural_network :recurrent_nn)
        (:residual_network :residual_neural_network)
        (:transformers :transformer)
        (:lightgbm :light_gradient_boosting_machine)
        (:matrix_profile :martrix_profile)
        (:mean_shift :mean_shift_clustering)
    }

    ?duplicate skos:prefLabel ?duplicateLabel .
};

# Rewire incoming triples so references to the duplicate concept now reference
# the canonical concept.
DELETE {
    ?s ?incomingPredicate ?duplicate .
}
INSERT {
    ?s ?incomingPredicate ?canonical .
}
WHERE {
    VALUES (?duplicate ?canonical) {
        (:multi_layer_perceptron :multilayer_perceptron)
        (:k_nearest_neighbors :k_nearest_neighbor)
        (:recurrent_neural_network :recurrent_nn)
        (:residual_network :residual_neural_network)
        (:transformers :transformer)
        (:lightgbm :light_gradient_boosting_machine)
        (:matrix_profile :martrix_profile)
        (:mean_shift :mean_shift_clustering)
    }

    ?s ?incomingPredicate ?duplicate .
    FILTER (?s != ?duplicate)
}
