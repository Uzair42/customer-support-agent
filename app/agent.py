# ruff: noqa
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

import datetime
from zoneinfo import ZoneInfo
from pydantic import BaseModel, Field

from google.adk.agents import LlmAgent, Context
from google.adk.workflow import Workflow, START, node
from google.adk.events.event import Event
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types
from app.tools import retrieve_shipping_faqs, search_item_shipping_details

# Robust auth setup
import os
import google.auth

if os.environ.get("GOOGLE_GENAI_USE_VERTEXAI", "True").lower() == "true":
    try:
        _, project_id = google.auth.default()
        os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
        os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
    except Exception:
        os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "False"


# 1. Pydantic schema for classification
class Classification(BaseModel):
    is_shipping_related: bool = Field(
        description="Whether the user query is related to shipping (rates, tracking, delivery, returns, shipping policies)."
    )
    reasoning: str = Field(
        description="A brief reason explaining why the query is related or unrelated to shipping."
    )


# 2. Classifier agent (LLM agent with output_schema)
classifier = LlmAgent(
    name="classifier",
    model=Gemini(
        model="gemini-2.5-flash",
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=(
        "You are an incoming query classifier for a shipping company. "
        "Analyze the user query and determine if it is related to shipping (such as shipping rates, tracking, delivery times, return policies, or courier questions). "
        "Set is_shipping_related to True if so, otherwise False."
    ),
    output_schema=Classification,
)


# 3. Router decision node (FunctionNode)
@node
def determine_route(node_input: dict, ctx: Context) -> Event:
    is_related = node_input.get("is_shipping_related", False)
    if is_related:
        return Event(route="shipping_related")  # type: ignore
    else:
        return Event(route="unrelated")  # type: ignore


# 4. Shipping FAQ agent (LLM agent)
shipping_faq_agent = LlmAgent(
    name="shipping_faq_agent",
    model=Gemini(
        model="gemini-2.5-flash",
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=(
        "You are an expert customer support agent for a shipping company. "
        "Answer the user's shipping question (regarding rates, tracking, delivery, returns, or documents) "
        "politely, accurately, and professionally. Use a helpful and supportive tone.\n\n"
        "Guidelines:\n"
        "1. First, search for answers in our internal policy database using retrieve_shipping_faqs.\n"
        "2. If retrieve_shipping_faqs does not return enough specific details about the item's specifications "
        "(such as the weight/dimensions of a particular vehicle or product), call search_item_shipping_details "
        "to perform a web search for the item's specifications.\n"
        "3. Synthesize the policy rules, rates, and item specifications to calculate/answer the user's shipping question."
    ),
    tools=[retrieve_shipping_faqs, search_item_shipping_details],
)


# 5. Polite decliner agent (LLM agent)
polite_decliner = LlmAgent(
    name="polite_decliner",
    model=Gemini(
        model="gemini-2.5-flash",
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=(
        "You are a customer support representative for a shipping company. "
        "Politely decline to answer the user's query, explaining that you are only configured to assist with "
        "shipping-related inquiries (such as rates, tracking, delivery, and returns)."
    ),
)


# 6. Workflow Definition
customer_support_workflow = Workflow(
    name="customer_support_workflow",
    edges=[
        (START, classifier),
        (classifier, determine_route),
        (
            determine_route,
            {
                "shipping_related": shipping_faq_agent,
                "unrelated": polite_decliner,
            },
        ),
    ],
    description="Routes queries to shipping FAQ or declines politely.",
)


# App wrapping the workflow as root_agent
root_agent = customer_support_workflow

app = App(
    root_agent=root_agent,
    name="app",
)
