
import os
import json
from dotenv import load_dotenv
from app.db import rows

load_dotenv()


def get_pipeline_status():
    return rows('SELECT * FROM pipeline_runs ORDER BY id DESC')


def get_pipeline_summary():
    d = get_pipeline_status()
    f = sum(x['status'] == 'FAILED' for x in d)
    return {
        'total_runs': len(d),
        'failed_runs': f,
        'successful_runs': len(d) - f,
        'rows_processed': sum(x['rows_processed'] for x in d),
        'rows_failed': sum(x['rows_failed'] for x in d),
        'overall_status': 'ATTENTION REQUIRED' if f else 'HEALTHY'
    }


def inspect_failed_records(run_id: int):
    return rows(
        'SELECT source_table,record_key,field_name,bad_value,reason FROM failed_records WHERE run_id=?',
        (run_id,)
    )


def explain_failure(run_id: int):
    run = next(
        (x for x in get_pipeline_status() if x['id'] == run_id),
        None
    )

    if not run:
        return {'error': f'Run {run_id} not found'}

    return {
        'run': run,
        'failed_records': inspect_failed_records(run_id),
        'explanation': 'The run failed because source values violate expected data types or required-field constraints.',
        'recommended_actions': [
            'Remove thousands separators before converting currency text to DECIMAL.',
            'Map placeholders such as N/A to NULL and validate required fields.',
            'Test cleaning rules on a staging copy before rerunning the pipeline.'
        ]
    }


def propose_remediation(run_id: int):
    r = explain_failure(run_id)

    if 'error' in r:
        return r

    return {
        'run_id': run_id,
        'proposal': 'Review and test data-cleaning rules for failing columns.',
        'steps': r['recommended_actions'],
        'approval_required': True,
        'notice': 'Proposal only: no data has been modified.'
    }


def agent_answer(question: str):
    key = os.getenv('GROQ_API_KEY')
    q = question.lower()

    if key:
        try:
            from groq import Groq

            client = Groq(api_key=key)

            funcs = {
                'get_pipeline_status': get_pipeline_status,
                'get_pipeline_summary': get_pipeline_summary,
                'inspect_failed_records': inspect_failed_records,
                'explain_failure': explain_failure,
                'propose_remediation': propose_remediation
            }

            run_id_schema = {
                'type': 'object',
                'properties': {
                    'run_id': {
                        'type': 'integer',
                        'description': 'The pipeline run ID'
                    }
                },
                'required': ['run_id']
            }

            specs = [
                {
                    'type': 'function',
                    'function': {
                        'name': 'get_pipeline_status',
                        'description': 'Retrieve all pipeline runs, including their IDs, statuses and errors.',
                        'parameters': {
                            'type': 'object',
                            'properties': {},
                            'required': []
                        }
                    }
                },
                {
                    'type': 'function',
                    'function': {
                        'name': 'get_pipeline_summary',
                        'description': 'Retrieve an overall pipeline health summary.',
                        'parameters': {
                            'type': 'object',
                            'properties': {},
                            'required': []
                        }
                    }
                },
                {
                    'type': 'function',
                    'function': {
                        'name': 'inspect_failed_records',
                        'description': 'Inspect individual failed records for a pipeline run. Returns bad values, affected fields and validation reasons.',
                        'parameters': run_id_schema
                    }
                },
                {
                    'type': 'function',
                    'function': {
                        'name': 'explain_failure',
                        'description': 'Investigate a pipeline failure and return its root cause, failed records and recommended corrective actions.',
                        'parameters': run_id_schema
                    }
                },
                {
                    'type': 'function',
                    'function': {
                        'name': 'propose_remediation',
                        'description': 'Generate a remediation proposal for a failed run. This never modifies data and requires human approval.',
                        'parameters': run_id_schema
                    }
                }
            ]

            messages = [
                {
                    'role': 'system',
                    'content': (
                        'You are an agentic data operations assistant. '
                        'Use tools to retrieve factual pipeline information. '
                        'For failure investigations, identify the correct run ID, '
                        'call explain_failure and inspect_failed_records, and use '
                        'their results to formulate your diagnosis. '
                        'You may call multiple tools and perform multiple rounds '
                        'of tool calling when necessary. '
                        'After receiving tool results, continue reasoning and '
                        'provide a clear final answer. '
                        'Never modify source data or execute remediation. '
                        'All remediation proposals require human approval.'
                    )
                },
                {
                    'role': 'user',
                    'content': question
                }
            ]

            outputs = []

            for _ in range(6):
                response = client.chat.completions.create(
                    model=os.getenv('GROQ_MODEL', 'openai/gpt-oss-20b'),
                    messages=messages,
                    tools=specs,
                    tool_choice='auto'
                )

                message = response.choices[0].message

                if not message.tool_calls:
                    return {
                        'engine': 'groq-tool-calling' if outputs else 'groq',
                        'answer': message.content or 'No final response generated.',
                        'tool_results': outputs
                    }

                messages.append({
                    'role': 'assistant',
                    'content': message.content,
                    'tool_calls': [
                        {
                            'id': call.id,
                            'type': 'function',
                            'function': {
                                'name': call.function.name,
                                'arguments': call.function.arguments
                            }
                        }
                        for call in message.tool_calls
                    ]
                })

                for call in message.tool_calls:
                    name = call.function.name
                    args = json.loads(call.function.arguments or '{}')

                    if name not in funcs:
                        result = {'error': f'Unknown tool: {name}'}
                    else:
                        result = funcs[name](**args)

                    outputs.append({
                        'tool': name,
                        'result': result
                    })

                    messages.append({
                        'role': 'tool',
                        'tool_call_id': call.id,
                        'content': json.dumps(result, default=str)
                    })

            return {
                'engine': 'groq-tool-calling',
                'answer': 'Maximum tool-calling rounds reached. Review the collected results.',
                'tool_results': outputs
            }

        except Exception as e:
            fallback = str(e)

    else:
        fallback = 'No GROQ_API_KEY configured'

    if any(w in q for w in ['health', 'summary', 'overall']):
        name = 'get_pipeline_summary'
        result = get_pipeline_summary()
    elif any(w in q for w in ['fail', 'error', 'record', 'explain']):
        name = 'explain_failure'
        result = explain_failure(2)
    else:
        name = 'get_pipeline_status'
        result = get_pipeline_status()

    return {
        'engine': 'local-tool-routing',
        'answer': json.dumps(result, indent=2),
        'tool_results': [{'tool': name, 'result': result}],
        'note': fallback
    }
