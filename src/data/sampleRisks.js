export const sampleRisks = [
  {
    risk_id: 'AI-R-001',
    title: 'Training data contains personal data without proper legal basis',
    category: 'Data',
    sub_category: 'Data privacy',
    description:
      'Personal data is scraped or ingested into training pipelines without a clear legal basis, inadequate notice, or missing records of processing.',
    mitigations: [
      {
        control_name: 'Data protection impact assessments for AI use cases',
        control_type: 'Preventive'
      },
      {
        control_name: 'Data minimisation and purpose limitation in data pipelines',
        control_type: 'Preventive'
      }
    ],
    references_tags: {
      references: ['GDPR'],
      tags: ['PII', 'training-data']
    }
  }
]
