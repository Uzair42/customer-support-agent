# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from google.adk.workflow import START, Workflow

from app.agent import classifier, customer_support_workflow, determine_route


def test_workflow_structure() -> None:
    """Verifies that the customer support workflow has the correct structure."""
    assert isinstance(customer_support_workflow, Workflow)
    assert customer_support_workflow.name == "customer_support_workflow"

    # Verify the nodes and edges structure
    edges = customer_support_workflow.edges
    assert len(edges) == 3

    # Check edge 0: START -> classifier
    e0 = edges[0]
    assert isinstance(e0, tuple)
    assert e0[0] == START
    assert e0[1] == classifier

    # Check edge 1: classifier -> determine_route
    e1 = edges[1]
    assert isinstance(e1, tuple)
    assert e1[0] == classifier
    assert e1[1] == determine_route

    # Check edge 2: determine_route -> routing dict
    e2 = edges[2]
    assert isinstance(e2, tuple)
    assert e2[0] == determine_route
    assert isinstance(e2[1], dict)
    assert "shipping_related" in e2[1]
    assert "unrelated" in e2[1]
