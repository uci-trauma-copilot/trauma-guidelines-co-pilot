import type { Answer } from './types'

export const foundAnswer: Answer = {
  question: 'What is the protocol for VTE prophylaxis?',
  found: true,
  answer:
    '### Blunt Hepatic Injury\nChemical DVT prophylaxis can be used in patients with isolated blunt hepatic injuries without increasing the failure rate of nonoperative management. The guideline does not establish a consensus on a safe time to start it. [1]\n\n### Blunt Splenic Injury\nEarly low molecular weight heparin did not increase the failure rate of nonoperative management or blood transfusion requirements in reported studies. The guideline does not establish a consensus on a safe time to start it. [2]',
  citations: [
    {
      n: 1,
      doc_title: 'Hepatic Injury, Blunt, Selective Nonoperative Management of 2012',
      page_number: 4,
    },
    {
      n: 2,
      doc_title: 'Splenic Injury, Blunt, Selective Nonoperative Management of 2012',
      page_number: 5,
    },
  ],
}

export const notFoundAnswer: Answer = {
  question: '',
  found: false,
  answer: 'No applicable recommendation was identified in the EAST guidelines.',
  citations: [],
}
